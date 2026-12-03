// Docusaurus plugin: keep the per-page docs data small (issue #17).
//
// With ~3,600 generated term pages, two pieces of docs-plugin data that every
// page downloads and parses were dominated by entries no page uses:
//
// 1. The "version" props (one chunk loaded by every docs page): besides the
//    sidebars, a `docs` map with the id, title and description of *every* doc
//    (~1.1 MB of JSON). The theme only reads it through `useDocById()`, i.e. in
//    <DocCard>, which renders sidebar category items: always sidebar docs.
// 2. The global data (bundled into main.js): a `docs` list with the id, path
//    and sidebar of every doc (~0.6 MB). The theme only reads it to find the
//    "active doc" for doc-type navbar items and the version banner/dropdown,
//    none of which this site uses (one version, plain navbar links).
//
// This plugin adds a webpack/Rspack loader that keeps, in both, only the docs
// that a sidebar references (plus each version's main doc). Anything it
// doesn't recognise is passed through unchanged.

const path = require('path');

/** @type {import('@docusaurus/types').PluginModule} */
module.exports = function trimDocsPropsPlugin() {
  return {
    name: 'trim-docs-props',
    configureWebpack() {
      return {
        module: {
          rules: [
            {
              // .docusaurus/docusaurus-plugin-content-docs/<pluginId>/p/<route>.json
              // and .docusaurus/globalData.json
              test: /[\\/]\.docusaurus[\\/](docusaurus-plugin-content-docs[\\/][^\\/]+[\\/]p[\\/][^\\/]+|globalData)\.json$/,
              use: [{loader: path.join(__dirname, 'loader.js')}],
            },
          ],
        },
      };
    },
  };
};
