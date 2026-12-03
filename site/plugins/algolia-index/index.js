// postBuild plugin: pushes the docs to the Algolia index used by DocSearch.
//
// It needs the Algolia *admin* key, read from the `adminApiKey` option
// (site/config/search.js passes process.env.ALGOLIA_ADMIN_API_KEY). Without
// it, the plugin logs "Skipping Algolia indexing" and does nothing: local
// builds, CI and Cloudflare preview builds don't touch the search index.
// Only the production build sets the key, as a Cloudflare Pages secret.
// `.env` files are not read: export the variable in the shell if you really
// mean to overwrite the production index from your machine.
// ALGOLIA_DRY_RUN=1 builds the records and prints a summary without pushing.
const algoliasearch = require('algoliasearch');
const fs = require('fs');
const path = require('path');
const matter = require('gray-matter');

// Removes MDX `{...}` expressions (props, JS, comments), braces balanced.
function stripExpressions(text) {
  let out = '';
  let depth = 0;
  for (const ch of text) {
    if (ch === '{') depth++;
    else if (ch === '}' && depth > 0) depth--;
    else if (depth === 0) out += ch;
  }
  return out;
}

// Plain text of a Markdown/MDX body, for the record's `content`.
function extractContent(markdown) {
  return stripExpressions(
    markdown
      .replace(/^\s*(import|export)\s[^\n]*$/gm, '') // MDX import/export lines
      .replace(/```[\s\S]*?```/g, '') // Remove code blocks
      .replace(/`[^`]*`/g, ''), // Remove inline code
  )
    .replace(/<head>[\s\S]*?<\/head>/g, '') // <head> blocks (meta tags)
    .replace(/<[A-Za-z][^>]*?\/>/gs, '') // self-closing JSX elements
    .replace(/<\/?[A-Za-z][^>]*>/g, '') // other tags, keep their text
    .replace(/<\/?>/g, '') // fragments
    .replace(/#{1,6}\s/g, '') // Remove headers
    .replace(/\*\*(.*?)\*\*/g, '$1') // Remove bold
    .replace(/\*(.*?)\*/g, '$1') // Remove italic
    .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1') // Remove links, keep text
    .replace(/\n+/g, ' ') // Replace newlines with spaces
    .replace(/\s+/g, ' ') // Normalize whitespace
    .trim();
}

const SECTION_LABELS = {
  abi: 'ABI',
  applications: 'Applications',
  bfo: 'BFO',
  cco: 'CCO',
};

/** "design-patterns" -> "Design Patterns" */
function sectionLabel(segment) {
  return SECTION_LABELS[segment] || segment.replace(/[-_]/g, ' ').replace(/\b\w/g, (l) => l.toUpperCase());
}

// One record per published doc, from the docs plugin's loaded content: the
// URL is the doc's permalink (the page's real, canonical URL), so generated
// pages, whose file paths differ from their slugs, are indexed correctly.
function docsRecords(plugins, siteDir, siteUrl) {
  const docsPlugin = plugins.find(
    (p) => p.name === 'docusaurus-plugin-content-docs' && (p.options.id ?? 'default') === 'default',
  );
  const versions = docsPlugin?.content?.loadedVersions ?? [];
  const records = [];
  for (const version of versions) {
    for (const doc of version.docs) {
      if (doc.unlisted || doc.draft || doc.frontMatter.algolia === false) continue;
      let body = '';
      try {
        const source = path.join(siteDir, doc.source.replace(/^@site\//, ''));
        body = extractContent(matter(fs.readFileSync(source, 'utf8')).content);
      } catch (error) {
        console.error(`Algolia: cannot read ${doc.source}: ${error.message}`);
      }
      const urlPath = doc.permalink;
      const sections = urlPath.split('/').filter(Boolean);
      const content = [doc.description, body].filter(Boolean).join(' ').substring(0, 8000);
      records.push({
        objectID: urlPath.replace(/^\//, '') || 'home',
        title: doc.title,
        content,
        url: `${siteUrl}${urlPath}`,
        hierarchy: {
          lvl0: sections.length ? sectionLabel(sections[0]) : 'Documentation',
          lvl1: doc.title,
          lvl2: null,
        },
        type: 'content',
        // Docusaurus-specific fields for faceting
        docusaurus_tag: 'default',
        language: 'en',
        lang: 'en',
        version: 'current',
        keywords: (doc.frontMatter.keywords || []).map(String),
        lastModified: doc.lastUpdatedAt ? new Date(doc.lastUpdatedAt).toISOString() : undefined,
        wordCount: content.split(/\s+/).length,
      });
    }
  }
  return records;
}

// Docusaurus plugin
module.exports = function algoliaIndexPlugin(context, options) {
  return {
    name: 'algolia-index-plugin',
    
    async postBuild({ siteConfig, plugins }) {
      // Get admin API key from environment or options
      const adminApiKey = options.adminApiKey || process.env.ALGOLIA_ADMIN_API_KEY;

      // ALGOLIA_DRY_RUN=1: build the records and print a summary, push nothing.
      if (process.env.ALGOLIA_DRY_RUN) {
        const records = docsRecords(plugins, context.siteDir, siteConfig.url);
        console.log(`Algolia dry run: ${records.length} records, e.g.`);
        console.log(JSON.stringify(records.slice(0, 2), null, 2));
        return;
      }

      // Only run if we have Algolia admin credentials
      if (!adminApiKey) {
        console.log('Skipping Algolia indexing: ALGOLIA_ADMIN_API_KEY is not set');
        return;
      }

      try {
        console.log('🔍 Starting Algolia indexing...');
        
        // Initialize Algolia client (v4 API)
        const client = algoliasearch(options.appId, adminApiKey);
        const index = client.initIndex(options.indexName);

        const records = docsRecords(plugins, context.siteDir, siteConfig.url);

        console.log(`📄 Found ${records.length} documents to index`);

        if (records.length === 0) {
          console.log('⚠️  No documents found to index');
          return;
        }

        // Clear existing index (v4 API)
        await index.clearObjects();
        console.log('🗑️  Cleared existing index');

        // Add records to Algolia in batches (v4 API)
        const batchSize = 100;
        const batches = [];
        
        for (let i = 0; i < records.length; i += batchSize) {
          batches.push(records.slice(i, i + batchSize));
        }

        let totalIndexed = 0;
        for (const batch of batches) {
          const { objectIDs } = await index.saveObjects(batch);
          const batchSize = batch.length;
          totalIndexed += batchSize;
          console.log(`📝 Indexed batch: ${batchSize} documents`);
        }

        console.log(`✅ Successfully indexed ${totalIndexed} documents to Algolia`);
        
        // Configure index settings for better search (v4 API)
        await index.setSettings({
            searchableAttributes: [
              'title',
              'hierarchy.lvl0',
              'hierarchy.lvl1', 
              'hierarchy.lvl2',
              'content'
            ],
            attributesToHighlight: [
              'title',
              'hierarchy.lvl0',
              'hierarchy.lvl1',
              'content'
            ],
            attributesToSnippet: [
              'content:20'
            ],
            // Critical: Add faceting attributes for Docusaurus
            attributesForFaceting: [
              'docusaurus_tag',
              'language',
              'lang',
              'version',
              'type'
            ],
            ranking: [
              'typo',
              'geo',
              'words',
              'filters',
              'proximity',
              'attribute',
              'exact',
              'custom'
            ],
            customRanking: [
              'desc(wordCount)'
            ]
        });
        
        console.log('⚙️  Updated index settings');
        console.log('🎉 Algolia indexing completed successfully!');
        
      } catch (error) {
        console.error('❌ Error during Algolia indexing:', error);
        throw error;
      }
    }
  };
};
