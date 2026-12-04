// Docusaurus plugin: client-side costs of a large route table (issue #17).
//
// The site has ~3,700 routes (one per generated ontology term). Docusaurus
// ships the whole route table in main.js, and three of its client features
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
// 3. Route matching. On every page load, Docusaurus matches the URL against
//    the whole route table three or four times, and react-router compiles
//    every route path it tries into a RegExp with path-to-regexp. Before the
//    match, that is every route sorted before the current page (all ~3,600
//    for the last ones, such as /ontology-essentials/top-level and /). On a
//    throttled mobile CPU it was the largest single cost after React itself.
//    pathToRegexp.js gives react-router (and only react-router) RegExps whose
//    exec() compares strings for static paths, with the same results.
//
// All three keep core's behaviour: same components, same chunks, same
// <link rel="prefetch"> tags, same route matches. Recheck them on Docusaurus
// upgrades (they rely on `@docusaurus/ComponentCreator`,
// `window.docusaurus.prefetch`, `__webpack_require__.gca`, all present from
// 2.x to 3.10, and on react-router 5 using path-to-regexp 1.x).

const path = require('path');

const reactRouterDir = path.dirname(require.resolve('react-router/package.json'));
// The copy of path-to-regexp react-router itself resolves (1.x).
const reactRouterPathToRegexp = require.resolve('path-to-regexp', {paths: [reactRouterDir]});
const pathToRegexpWrapper = path.join(__dirname, 'pathToRegexp.js');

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
        module: {
          rules: [
            // Scoped aliases: react-router's `path-to-regexp` import gets the
            // wrapper, and the wrapper's import gets react-router's copy.
            {
              include: reactRouterDir,
              resolve: {alias: {'path-to-regexp$': pathToRegexpWrapper}},
            },
            {
              include: pathToRegexpWrapper,
              resolve: {alias: {'path-to-regexp$': reactRouterPathToRegexp}},
            },
          ],
        },
      };
    },
  };
};
