// Legacy URL redirects (ADR 0001, D6).
//
// The legacy site served term pages under /{abi,bfo,cco}/{Continuant,Occurrent}/...,
// with capitals and spaces. generator/redirects.py maps every legacy path, in
// normalised form, to its new page in site/static/legacy-redirects.json. The
// Pages Functions on those prefixes (functions/{bfo,cco}/[[path]].js, and the
// /abi Function of #14) call `handleLegacy` with that map: a known path gets a
// single 301 to a page that returns 200, anything else falls through to the
// static asset (or the 404 page).
//
// No imports: this module is pure so that it can be unit-tested with Node
// (generator/tests/test_redirects.py checks `normalise` against Python).

/**
 * Normalised form of a URL path, identical to `normalise` in
 * generator/redirects.py: percent-decode once, lowercase, collapse repeated
 * `/`, strip one trailing `/` (except the root), drop query and fragment.
 * Returns null when the path can't be percent-decoded.
 * @param {string} path
 * @returns {string | null}
 */
export function normalise(path) {
  let p = path.split("#", 1)[0].split("?", 1)[0];
  try {
    p = decodeURIComponent(p);
  } catch {
    return null;
  }
  p = p.toLowerCase().replace(/\/{2,}/g, "/");
  if (p.length > 1 && p.endsWith("/")) p = p.slice(0, -1);
  return p || "/";
}

/**
 * The new path for a request URL, or null when it isn't a legacy URL (or is
 * already the target itself, which would loop).
 * @param {URL} url
 * @param {Record<string, string>} map normalised legacy path -> new path
 * @returns {string | null}
 */
export function legacyTarget(url, map) {
  const key = normalise(url.pathname);
  if (key === null || !Object.prototype.hasOwnProperty.call(map, key)) return null;
  const target = map[key];
  return target === url.pathname ? null : target;
}

/**
 * 301 response for a legacy URL, or null. The Location is absolute, on the
 * request's origin (so previews redirect to themselves), and keeps the query.
 * @param {Request} request
 * @param {Record<string, string>} map
 * @returns {Response | null}
 */
export function legacyRedirect(request, map) {
  if (request.method !== "GET" && request.method !== "HEAD") return null;
  const url = new URL(request.url);
  const target = legacyTarget(url, map);
  if (target === null) return null;
  const location = new URL(target, url.origin);
  location.search = url.search;
  return new Response(null, {
    status: 301,
    headers: {
      Location: location.href,
      "Cache-Control": "public, max-age=86400",
    },
  });
}

/**
 * Pages Function handler: the legacy redirect, else the static asset.
 * @param {{request: Request, next: () => Promise<Response>}} context
 * @param {Record<string, string>} map
 */
export function handleLegacy(context, map) {
  return legacyRedirect(context.request, map) ?? context.next();
}
