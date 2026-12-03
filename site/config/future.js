// @ts-check
// Build performance (issue #17): Docusaurus Faster and the plugins that keep
// the per-page payload small.

// Docusaurus Faster (stable since 3.10): Rspack instead of webpack, SWC to
// transpile and minify JS, Lightning CSS to minify CSS, and static pages
// rendered in worker threads. Needs the `@docusaurus/faster` package.
// Every flag is on except Rspack's persistent cache: CI and Cloudflare build
// from a cold cache, and writing it raised peak memory from ~7.8 GB to
// ~10 GB on a 4-CPU build without making the build faster.
// SSG worker threads require the v4 flag that stops passing the rendered
// <head> of every page to postBuild plugins (none of ours reads it).
/** @type {import('@docusaurus/types').Config['future']} */
const future = {
  faster: {
    swcJsLoader: true,
    swcJsMinimizer: true,
    swcHtmlMinimizer: true,
    lightningCssMinimizer: true,
    mdxCrossCompilerCache: true,
    rspackBundler: true,
    rspackPersistentCache: false,
    ssgWorkerThreads: true,
    gitEagerVcs: true,
  },
  v4: {removeLegacyPostBuildHeadAttribute: true},
};

// trim-docs-props drops, from the docs data every page downloads (version
// props, global data in main.js), the ~3,600 generated term pages that no
// sidebar shows. large-route-table defers the per-route work Docusaurus does
// on every page load (route components, link prefetching) for those routes.
const plugins = [require.resolve("../plugins/trim-docs-props"), require.resolve("../plugins/large-route-table")];

module.exports = {future, plugins};
