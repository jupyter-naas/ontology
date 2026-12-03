// Dereferenceable ontology.naas.ai IRIs (ADR 0001 D7, issue #14).
//
// An IRI such as http://ontology.naas.ai/abi/hasBackingDataSource names a
// concept, not a document. Following the W3C "Cool URIs for the Semantic Web"
// convention for slash namespaces, the Pages Functions on the IRI namespaces
// (functions/{abi,nexus,x}/[[path]].js) answer it with a 303 See Other:
//
//   Accept: text/html, */* or none -> 303 to the term's page   (/abi/has-backing-data-source)
//   Accept: text/turtle            -> 303 to the module file   (/ontologies/DataSourceOntology.ttl)
//   Accept: application/rdf+xml    -> 303 to the module file   (/ontologies/DataSourceOntology.rdf)
//   nothing acceptable             -> 406
//
// always with `Vary: Accept`. The IRI -> page map is site/static/iri-map.json,
// written by generator/iri_map.py and fetched as a static asset (not bundled
// into the Function), then kept in memory for the life of the isolate.
//
// Lookup order: the exact, case-sensitive IRI path in iri-map.json; then the
// legacy redirects (functions/_lib/legacy.js, passed in by the caller); then
// context.next(), the static page or the 404 page.
//
// `_headers` don't apply to Function responses (D6), so every response of
// these Functions gets SECURITY_HEADERS here.
//
// No imports: this module is pure so that it can be unit-tested with Node
// (generator/tests/iri.test.mjs).

export const IRI_MAP_PATH = "/iri-map.json";

/** Representations the Functions can redirect to, in server preference order. */
export const REPRESENTATIONS = [
  {name: "html", types: ["text/html", "application/xhtml+xml"]},
  {name: "turtle", types: ["text/turtle", "application/x-turtle"]},
  {name: "rdfxml", types: ["application/rdf+xml"]},
];

/** Same as the static pages get by default on Pages, plus nosniff. */
export const SECURITY_HEADERS = {
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "X-Frame-Options": "SAMEORIGIN",
};

const CACHE_CONTROL = "public, max-age=3600";

/**
 * Parse an Accept header into media ranges.
 * @param {string} accept
 * @returns {{type: string, subtype: string, q: number}[]}
 */
export function parseAccept(accept) {
  const ranges = [];
  for (const part of accept.split(",")) {
    const [range, ...params] = part.split(";").map((s) => s.trim());
    const match = /^([a-z0-9!#$%&'*+.^_`|~-]+)\/([a-z0-9!#$%&'*+.^_`|~-]+)$/i.exec(range ?? "");
    if (!match) continue;
    let q = 1;
    for (const param of params) {
      const [name, value] = param.split("=").map((s) => s.trim());
      if (name?.toLowerCase() === "q") {
        q = /^(0(\.\d{0,3})?|1(\.0{0,3})?)$/.test(value ?? "") ? Number(value) : 0;
      }
    }
    const type = match[1].toLowerCase();
    const subtype = match[2].toLowerCase();
    if (type === "*" && subtype !== "*") continue; // "*/json" is not a valid range
    ranges.push({type, subtype, q});
  }
  return ranges;
}

/**
 * Quality and specificity of a media type under the parsed ranges: the most
 * specific matching range wins (RFC 9110 12.5.1). Specificity is 2 for an
 * exact match, 1 for `type/*`, 0 for `*\/*`, -1 when nothing matches.
 */
function quality(mediaType, ranges) {
  const [type, subtype] = mediaType.split("/");
  let best = {q: 0, specificity: -1};
  for (const r of ranges) {
    let specificity = -1;
    if (r.type === type && r.subtype === subtype) specificity = 2;
    else if (r.type === type && r.subtype === "*") specificity = 1;
    else if (r.type === "*" && r.subtype === "*") specificity = 0;
    if (specificity > best.specificity) best = {q: r.q, specificity};
  }
  return best;
}

/**
 * The representation to serve for an Accept header: "html", "turtle",
 * "rdfxml", or null when none is acceptable (406). No or an empty Accept
 * means HTML. Ties on q go to the explicitly named type, then to the server
 * preference (HTML first), so `*\/*` gets HTML.
 * @param {string | null | undefined} accept
 * @returns {"html" | "turtle" | "rdfxml" | null}
 */
export function negotiate(accept) {
  if (accept == null || accept.trim() === "") return "html";
  const ranges = parseAccept(accept);
  if (ranges.length === 0) return "html"; // unparseable: treat as no preference
  let best = null;
  REPRESENTATIONS.forEach((rep, order) => {
    // A representation's aliases: the most specific match decides, so
    // "*/*, text/html;q=0" excludes HTML even though application/xhtml+xml matches */*.
    let match = {q: 0, specificity: -1};
    for (const mediaType of rep.types) {
      const m = quality(mediaType, ranges);
      if (m.specificity > match.specificity || (m.specificity === match.specificity && m.q > match.q)) match = m;
    }
    const {q, specificity} = match;
    if (q <= 0) return;
    if (
      best === null ||
      q > best.q ||
      (q === best.q && specificity > best.specificity) ||
      (q === best.q && specificity === best.specificity && order < best.order)
    ) {
      best = {name: rep.name, q, specificity, order};
    }
  });
  return best === null ? null : best.name;
}

/**
 * The iri-map.json entry for a request path, or null. Exact, case-sensitive
 * match on the path as sent, then on its percent-decoded form.
 * @param {string} pathname
 * @param {Record<string, {page: string, ttl: string}>} map
 */
export function lookup(pathname, map) {
  const has = (key) => Object.prototype.hasOwnProperty.call(map, key);
  if (has(pathname)) return map[pathname];
  try {
    const decoded = decodeURIComponent(pathname);
    if (decoded !== pathname && has(decoded)) return map[decoded];
  } catch {
    // malformed percent-encoding: not an IRI path
  }
  return null;
}

/** The RDF/XML file published next to a Turtle file (generator/ttl_export.py). */
export const rdfPath = (ttl) => ttl.replace(/\.ttl$/, ".rdf");

/** Copy of `response` with the security headers (and `extra`) set. */
export function withHeaders(response, extra = {}) {
  const out = new Response(response.body, response);
  for (const [name, value] of Object.entries({...SECURITY_HEADERS, ...extra})) out.headers.set(name, value);
  return out;
}

const escapeHtml = (s) =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const iriRef = (s) => `<${s.replace(/[<>"{}|^`\\\s]/g, (c) => encodeURIComponent(c))}>`;

/**
 * Response for an IRI with an iri-map.json entry, or null to serve the page in
 * place (the IRI's own page has the IRI's path and HTML was asked for).
 * @param {Request} request
 * @param {{page: string, ttl: string}} entry
 * @param {string} [iriOrigin] origin the IRIs are minted on
 * @returns {Response | null}
 */
export function iriResponse(request, entry, iriOrigin = "http://ontology.naas.ai") {
  const url = new URL(request.url);
  const head = request.method === "HEAD";
  const page = new URL(entry.page, url.origin).href;
  const ttl = new URL(entry.ttl, url.origin).href;
  const rdf = new URL(rdfPath(entry.ttl), url.origin).href;
  const common = {
    Vary: "Accept",
    "Cache-Control": CACHE_CONTROL,
    "Access-Control-Allow-Origin": "*",
    Link: `<${page}>; rel="describedby"; type="text/html", <${ttl}>; rel="describedby"; type="text/turtle", <${rdf}>; rel="describedby"; type="application/rdf+xml"`,
    ...SECURITY_HEADERS,
  };
  const kind = negotiate(request.headers.get("Accept"));
  if (kind === null) {
    const body = "406 Not Acceptable. Available: text/html, text/turtle, application/rdf+xml.\n";
    return new Response(head ? null : body, {
      status: 406,
      headers: {...common, "Content-Type": "text/plain; charset=utf-8"},
    });
  }
  if (kind === "html" && entry.page === url.pathname) return null;

  // A short body in the requested format, for clients that don't follow
  // redirects: it says where the IRI is described.
  const iri = iriOrigin + url.pathname;
  let location, contentType, body;
  if (kind === "turtle") {
    location = ttl;
    contentType = "text/turtle; charset=utf-8";
    body =
      "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n" +
      `${iriRef(iri)} rdfs:isDefinedBy ${iriRef(ttl)} ;\n    rdfs:seeAlso ${iriRef(page)} .\n`;
  } else if (kind === "rdfxml") {
    location = rdf;
    contentType = "application/rdf+xml; charset=utf-8";
    body =
      '<?xml version="1.0" encoding="utf-8"?>\n' +
      '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#">\n' +
      `  <rdf:Description rdf:about="${escapeHtml(iri)}">\n` +
      `    <rdfs:isDefinedBy rdf:resource="${escapeHtml(rdf)}"/>\n` +
      `    <rdfs:seeAlso rdf:resource="${escapeHtml(page)}"/>\n` +
      "  </rdf:Description>\n</rdf:RDF>\n";
  } else {
    location = page;
    contentType = "text/html; charset=utf-8";
    body = `<!doctype html><title>See Other</title><p>See <a href="${escapeHtml(page)}">${escapeHtml(page)}</a>.</p>\n`;
  }
  return new Response(head ? null : body, {
    status: 303,
    headers: {...common, Location: location, "Content-Type": contentType},
  });
}

let cachedMap = null;

/**
 * iri-map.json, fetched once per isolate from the static assets. A failed
 * fetch isn't cached (the next request retries) and gives an empty map.
 * @param {{request: Request, env: {ASSETS: {fetch: typeof fetch}}}} context
 */
export async function loadIriMap(context) {
  if (cachedMap !== null) return cachedMap;
  const response = await context.env.ASSETS.fetch(new URL(IRI_MAP_PATH, context.request.url));
  if (!response.ok) return {};
  cachedMap = await response.json();
  return cachedMap;
}

/** Test helper: forget the cached map. */
export function resetIriMapCache() {
  cachedMap = null;
}

/**
 * Pages Function handler for an IRI namespace.
 * @param {{request: Request, env: any, next: () => Promise<Response>}} context
 * @param {(context: any) => Response | null} [legacy] legacy redirect lookup, tried after the IRI map
 */
export async function handleIri(context, legacy) {
  const {request} = context;
  if (request.method === "GET" || request.method === "HEAD") {
    const url = new URL(request.url);
    const entry = lookup(url.pathname, await loadIriMap(context));
    if (entry !== null) {
      const response = iriResponse(request, entry);
      if (response !== null) return response;
      // The IRI's own page is at the IRI's path: serve it, varying on Accept.
      return withHeaders(await context.next(), {Vary: "Accept", "Access-Control-Allow-Origin": "*"});
    }
    const redirect = legacy ? legacy(context) : null;
    if (redirect) return withHeaders(redirect);
  }
  return withHeaders(await context.next());
}
