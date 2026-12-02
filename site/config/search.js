// @ts-check
// Search: Algolia DocSearch (client side) and the index-push plugin (postBuild).

// themeConfig.algolia — public, search-only key.
const algolia = {
  appId: "NGBDVK8FYQ",
  apiKey: "f6ee1784b03f118828d7de35b9f7c178",
  indexName: "ontology.naas.ai",
  contextualSearch: true,
};

// Pushes the docs to the Algolia index after the build. It is skipped when
// ALGOLIA_ADMIN_API_KEY is not set (local builds, CI on pull requests).
const plugins = [
  [
    require.resolve("../plugins/algolia-index"),
    {
      appId: "NGBDVK8FYQ",
      adminApiKey: process.env.ALGOLIA_ADMIN_API_KEY,
      indexName: "ontology.naas.ai",
    },
  ],
];

module.exports = {algolia, plugins};
