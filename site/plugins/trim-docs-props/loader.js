// Webpack/Rspack loader used by index.js. Keeps only the docs a sidebar shows:
// - in a version props file: the `version.docs` map entries;
// - in globalData.json: each docs version's `docs` list entries.

/** Doc ids referenced by a sidebar tree. */
function sidebarDocIds(items, ids = new Set()) {
  for (const item of items || []) {
    if (item.docId) ids.add(item.docId);
    if (item.type === 'doc' && item.id) ids.add(item.id);
    if (item.link && item.link.docId) ids.add(item.link.docId);
    if (item.items) sidebarDocIds(item.items, ids);
  }
  return ids;
}

function trimVersionProps(props) {
  const version = props && props.version;
  if (!version || !version.docsSidebars || !version.docs || typeof version.docs !== 'object') {
    return null;
  }
  const keep = new Set();
  for (const sidebar of Object.values(version.docsSidebars)) sidebarDocIds(sidebar, keep);
  const docs = {};
  for (const [id, doc] of Object.entries(version.docs)) {
    if (keep.has(id)) docs[id] = doc;
  }
  return {...props, version: {...version, docs}};
}

function trimGlobalData(data) {
  const docsPlugins = data && data['docusaurus-plugin-content-docs'];
  if (!docsPlugins || typeof docsPlugins !== 'object') return null;
  const out = {...data, 'docusaurus-plugin-content-docs': {}};
  for (const [pluginId, plugin] of Object.entries(docsPlugins)) {
    out['docusaurus-plugin-content-docs'][pluginId] = {
      ...plugin,
      versions: (plugin.versions || []).map((version) => ({
        ...version,
        docs: Array.isArray(version.docs)
          ? version.docs.filter((doc) => doc.sidebar || doc.id === version.mainDocId)
          : version.docs,
      })),
    };
  }
  return out;
}

function trim(source) {
  let json;
  try {
    json = JSON.parse(source);
  } catch (e) {
    return source;
  }
  const trimmed = trimVersionProps(json) || trimGlobalData(json);
  return trimmed ? JSON.stringify(trimmed) : source;
}

module.exports = function trimDocsPropsLoader(source) {
  return trim(typeof source === 'string' ? source : source.toString('utf8'));
};
module.exports.trim = trim;
