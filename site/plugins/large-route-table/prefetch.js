// See index.js (2). Replaces `window.docusaurus.prefetch`, which <Link> calls when
// a link becomes visible, with an idle-time queue over an index of the route
// chunks. Same result as core: a <link rel="prefetch"> for each chunk of each
// route that matches the link (core `docusaurus.js` and `prefetch.js`).
import {matchPath} from '@docusaurus/router';
import routes from '@generated/routes';
import routesChunkNames from '@generated/routesChunkNames';

// Work per idle callback. Lighthouse multiplies observed task durations by
// its CPU slowdown (4x on mobile), so a slice must stay well under 50 / 4 ms
// to never count as a long task.
const SLICE_MS = 4;

const queue = [];
const fetchedRoutes = new Set();
const fetchedUrls = new Set();
let scheduled = false;

// Route path -> chunk names, built once and incrementally (core rescans all
// ~3,700 entries of routesChunkNames with a regex for every link).
const index = new Map();
let pending = null;

function leafValues(value, out) {
  if (value && typeof value === 'object') {
    for (const v of Object.values(value)) leafValues(v, out);
  } else if (value !== undefined) {
    out.push(value);
  }
  return out;
}

function indexStep(deadline) {
  pending ??= Object.keys(routesChunkNames);
  while (pending.length > 0 && performance.now() < deadline) {
    const key = pending.pop();
    // "/bfo/process-1a2" -> "/bfo/process": drop the route hash, as core does.
    const routePath = key.replace(/-[^-]+$/, '');
    const list = index.get(routePath) ?? [];
    leafValues(routesChunkNames[key], list);
    index.set(routePath, list);
  }
  return pending.length === 0;
}

// Static exact routes (all the doc pages) are compared as strings, the way
// matchPath would match them (case-insensitive, optional trailing slash);
// other routes go through matchPath.
const staticPaths = new WeakMap();
const normalize = (p) => (p.length > 1 && p.endsWith('/') ? p.slice(0, -1) : p).toLowerCase();

function staticPath(route) {
  if (!staticPaths.has(route)) {
    const isStatic = route.exact && !route.strict && !route.sensitive && !/[:*?+()]/.test(route.path);
    staticPaths.set(route, isStatic ? normalize(route.path) : null);
  }
  return staticPaths.get(route);
}

function matchRoute(route, pathname, normalized) {
  const fixed = staticPath(route);
  if (fixed !== null) return fixed === normalized ? {path: route.path, url: route.path, params: {}, isExact: true} : null;
  return matchPath(pathname, route);
}

// react-router-config's matchRoutes, on Docusaurus' own matchPath.
function matchRoutes(routeList, pathname, branch = [], normalized = normalize(pathname)) {
  routeList.some((route) => {
    const match = route.path
      ? matchRoute(route, pathname, normalized)
      : branch.length > 0
        ? branch[branch.length - 1].match
        : {path: '/', url: '/', params: {}, isExact: pathname === '/'};
    if (match) {
      branch.push({route, match});
      if (route.routes) matchRoutes(route.routes, pathname, branch, normalized);
    }
    return match;
  });
  return branch;
}

function prefetchUrl(url) {
  fetchedUrls.add(url);
  const link = document.createElement('link');
  link.rel = 'prefetch';
  link.href = url;
  document.head.appendChild(link);
}

function prefetchRoute(routePath) {
  for (const {route} of matchRoutes(routes, routePath)) {
    for (const chunkName of index.get(route.path) ?? []) {
      // eslint-disable-next-line no-undef, camelcase
      const url = __webpack_require__.gca(chunkName);
      // As in core: a chunk webpack merged into another one has no URL.
      if (url && !url.includes('undefined') && !fetchedUrls.has(url)) prefetchUrl(url);
    }
  }
}

function drain() {
  scheduled = false;
  const deadline = performance.now() + SLICE_MS;
  if (indexStep(deadline)) {
    while (queue.length > 0 && performance.now() < deadline) {
      try {
        prefetchRoute(queue.shift());
      } catch (e) {
        // Prefetching is an optimisation: never let it break the page.
      }
    }
  }
  if (queue.length > 0) schedule();
}

function schedule() {
  if (scheduled) return;
  scheduled = true;
  if (typeof window.requestIdleCallback === 'function') {
    window.requestIdleCallback(drain, {timeout: 10000});
  } else {
    window.setTimeout(drain, 50);
  }
}

// Same opt-out as core: no prefetching on slow or data-saving connections.
const slowConnection = () => navigator.connection?.effectiveType?.includes('2g') || navigator.connection?.saveData;

function prefetch(routePath) {
  if (fetchedRoutes.has(routePath) || slowConnection()) return false;
  fetchedRoutes.add(routePath);
  queue.push(routePath);
  schedule();
  return true;
}

function install() {
  const current = window.docusaurus;
  if (!current || current.prefetch === prefetch) return;
  window.docusaurus = Object.freeze({...current, prefetch});
}

// Runs in a layout effect on the first render (hydration) and after each
// navigation; <Link> only calls prefetch later, from an IntersectionObserver.
export function onRouteDidUpdate() {
  if (typeof window !== 'undefined') install();
}
