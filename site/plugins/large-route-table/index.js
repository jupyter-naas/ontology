// Docusaurus plugin: client-side costs of a large route table (issue #17).
//
// The site has ~3,700 routes (one per generated ontology term). Docusaurus
// ships the whole route table in main.js, and two of its client features
// scale with it on every page load:
//
// 1. Route components. The generated routes.js calls ComponentCreator() for
//    every route when main.js is evaluated, and each call builds a
//    react-loadable component (chunk map, registry lookups, loader closures)
//    although a page renders only the few routes it matches. ComponentCreator.js
//    defers that work to the first render or preload of each route.
// 2. Link prefetching. Docusaurus prefetches the chunks of every internal
//    link as soon as it scrolls into view. Core matches the link against the
//    whole route table and then rescans every route's chunk list with a regex
//    (`docusaurus.js`), a few milliseconds per link, for the dozens of links
//    a term page shows right after hydration. prefetch.js does the same
//    prefetching from an index, in idle callbacks, a few ms at a time.
//
// Both keep core's behaviour: same components, same chunks, same
// <link rel="prefetch"> tags. Recheck them on Docusaurus upgrades (they rely
// on `@docusaurus/ComponentCreator`, `window.docusaurus.prefetch` and
// `__webpack_require__.gca`, all present from 2.x to 3.10).

const path = require('path');

/** @type {import('@docusaurus/types').PluginModule} */
module.exports = function largeRouteTablePlugin() {
  return {
    name: 'large-route-table',
    getClientModules() {
      return [path.join(__dirname, 'prefetch.js')];
    },
    configureWebpack() {
      return {
        resolve: {
          alias: {
            // Same key as core's alias, so this one replaces it.
            '@docusaurus/ComponentCreator': path.join(__dirname, 'ComponentCreator.js'),
          },
        },
      };
    },
  };
};
