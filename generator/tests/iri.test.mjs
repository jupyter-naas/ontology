// Unit tests for functions/_lib/iri.js (ADR 0001 D7, #14).
//
// Run: node --test generator/tests/iri.test.mjs (also run by test_iri_map.py,
// so `npm run test:generator` covers them). Needs Node >= 18, no dependencies.

import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {test} from "node:test";

const ROOT = new URL("../../", import.meta.url);
// The functions/ modules are ES modules in a CommonJS package: load them as data URLs.
const load = (path) =>
  import("data:text/javascript," + encodeURIComponent(readFileSync(new URL(path, ROOT), "utf8")));
const iri = await load("functions/_lib/iri.js");
const legacy = await load("functions/_lib/legacy.js");

const ORIGIN = "https://preview.ontology-f2a.pages.dev";
const IRI_MAP = {
  "/abi/hasBackingDataSource": {page: "/abi/has-backing-data-source", ttl: "/ontologies/abi.ttl"},
  "/abi/latitude": {page: "/abi/latitude", ttl: "/ontologies/abi.ttl"},
  "/abi/Person": {page: "/abi/person", ttl: "/ontologies/abi.ttl"},
  "/x/XOntology": {page: "/applications", ttl: "/ontologies/applications.ttl"},
};
const LEGACY_MAP = {"/abi/continuant/agent": "/abi/agent"};

function context(path, {accept, method = "GET", assets = IRI_MAP} = {}) {
  const headers = new Headers();
  if (accept !== undefined) headers.set("Accept", accept);
  const calls = {next: 0, assets: 0};
  return {
    calls,
    request: new Request(ORIGIN + path, {method, headers}),
    env: {
      ASSETS: {
        fetch: async (url) => {
          calls.assets++;
          assert.equal(new URL(url).pathname, "/iri-map.json");
          return assets === null ? new Response("nope", {status: 404}) : Response.json(assets);
        },
      },
    },
    next: async () => {
      calls.next++;
      return new Response("static page", {status: 200, headers: {"Content-Type": "text/html"}});
    },
  };
}

const abiHandler = (ctx) => iri.handleIri(ctx, ({request}) => legacy.legacyRedirect(request, LEGACY_MAP));

test("negotiate: no, empty or wildcard Accept gives HTML", () => {
  for (const accept of [undefined, null, "", "   ", "*/*", "text/*", "garbage", "*/*;q=0.5"]) {
    assert.equal(iri.negotiate(accept), "html", String(accept));
  }
});

test("negotiate: browsers get HTML", () => {
  const chrome = "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8";
  assert.equal(iri.negotiate(chrome), "html");
  assert.equal(iri.negotiate("application/xhtml+xml"), "html");
});

test("negotiate: RDF clients get Turtle or RDF/XML", () => {
  assert.equal(iri.negotiate("text/turtle"), "turtle");
  assert.equal(iri.negotiate("application/x-turtle"), "turtle");
  assert.equal(iri.negotiate("text/turtle, */*;q=0.1"), "turtle");
  assert.equal(iri.negotiate("application/rdf+xml"), "rdfxml");
  assert.equal(iri.negotiate("application/rdf+xml;q=0.9, text/turtle;q=0.8"), "rdfxml");
  assert.equal(iri.negotiate("text/turtle;q=0.5, application/rdf+xml;q=0.6, text/html;q=0.1"), "rdfxml");
  // rdflib's default Accept when it parses a URL
  assert.equal(
    iri.negotiate("application/rdf+xml, text/rdf+xml, text/xml;q=0.1, application/xhtml+xml;q=0.1, text/html;q=0.1"),
    "rdfxml",
  );
  // the explicit type beats the wildcard at the same q
  assert.equal(iri.negotiate("*/*, text/turtle"), "turtle");
  // case-insensitive media types
  assert.equal(iri.negotiate("Text/Turtle"), "turtle");
});

test("negotiate: ties go to HTML, then Turtle", () => {
  assert.equal(iri.negotiate("text/turtle, text/html"), "html");
  assert.equal(iri.negotiate("application/rdf+xml, text/turtle"), "turtle");
});

test("negotiate: q=0 excludes, nothing acceptable gives null", () => {
  assert.equal(iri.negotiate("application/ld+json"), null);
  assert.equal(iri.negotiate("application/json, image/png"), null);
  assert.equal(iri.negotiate("text/html;q=0, */*;q=0"), null);
  assert.equal(iri.negotiate("*/*, text/html;q=0"), "turtle");
  assert.equal(iri.negotiate("text/turtle;q=0, */*"), "html");
  assert.equal(iri.negotiate("text/turtle;q=2"), null); // invalid q counts as 0
});

test("lookup: exact and case-sensitive, decoded fallback", () => {
  assert.deepEqual(iri.lookup("/abi/hasBackingDataSource", IRI_MAP), IRI_MAP["/abi/hasBackingDataSource"]);
  assert.equal(iri.lookup("/abi/hasbackingdatasource", IRI_MAP), null);
  assert.equal(iri.lookup("/abi/hasBackingDataSource/", IRI_MAP), null);
  assert.deepEqual(iri.lookup("/abi/%50erson", IRI_MAP), IRI_MAP["/abi/Person"]);
  assert.equal(iri.lookup("/abi/%E0%A4%A", IRI_MAP), null);
  assert.equal(iri.lookup("/abi/constructor", IRI_MAP), null);
  assert.equal(iri.lookup("/abi/__proto__", IRI_MAP), null);
});

test("IRI with Accept text/html: 303 to the page, Vary: Accept, security headers", async () => {
  iri.resetIriMapCache();
  const res = await abiHandler(context("/abi/hasBackingDataSource", {accept: "text/html"}));
  assert.equal(res.status, 303);
  assert.equal(res.headers.get("Location"), `${ORIGIN}/abi/has-backing-data-source`);
  assert.equal(res.headers.get("Vary"), "Accept");
  assert.equal(res.headers.get("X-Content-Type-Options"), "nosniff");
  assert.equal(res.headers.get("Access-Control-Allow-Origin"), "*");
  assert.match(res.headers.get("Content-Type"), /^text\/html/);
  assert.match(res.headers.get("Link"), /rel="describedby"; type="text\/turtle"/);
});

test("IRI without Accept: 303 to the page", async () => {
  const res = await abiHandler(context("/abi/hasBackingDataSource"));
  assert.equal(res.status, 303);
  assert.equal(res.headers.get("Location"), `${ORIGIN}/abi/has-backing-data-source`);
});

test("IRI with Accept text/turtle: 303 to the .ttl, body is Turtle", async () => {
  const res = await abiHandler(context("/abi/hasBackingDataSource", {accept: "text/turtle"}));
  assert.equal(res.status, 303);
  assert.equal(res.headers.get("Location"), `${ORIGIN}/ontologies/abi.ttl`);
  assert.equal(res.headers.get("Vary"), "Accept");
  assert.match(res.headers.get("Content-Type"), /^text\/turtle/);
  const body = await res.text();
  assert.match(body, /<http:\/\/ontology\.naas\.ai\/abi\/hasBackingDataSource> rdfs:isDefinedBy/);
});

test("IRI with Accept application/rdf+xml: 303 to the .rdf", async () => {
  const res = await abiHandler(context("/abi/hasBackingDataSource", {accept: "application/rdf+xml"}));
  assert.equal(res.status, 303);
  assert.equal(res.headers.get("Location"), `${ORIGIN}/ontologies/abi.rdf`);
  assert.match(await res.text(), /rdf:about="http:\/\/ontology\.naas\.ai\/abi\/hasBackingDataSource"/);
});

test("IRI with an unsupported Accept: 406", async () => {
  const res = await abiHandler(context("/abi/hasBackingDataSource", {accept: "application/ld+json"}));
  assert.equal(res.status, 406);
  assert.equal(res.headers.get("Vary"), "Accept");
  assert.equal(res.headers.get("Location"), null);
});

test("HEAD: same status and headers, no body", async () => {
  const res = await abiHandler(context("/abi/hasBackingDataSource", {method: "HEAD"}));
  assert.equal(res.status, 303);
  assert.equal(res.headers.get("Location"), `${ORIGIN}/abi/has-backing-data-source`);
  assert.equal(res.body, null);
});

test("IRI whose page has the same path: HTML served in place, RDF redirected", async () => {
  const ctx = context("/abi/latitude", {accept: "text/html"});
  const res = await abiHandler(ctx);
  assert.equal(res.status, 200);
  assert.equal(ctx.calls.next, 1);
  assert.equal(res.headers.get("Vary"), "Accept");
  assert.equal(await res.text(), "static page");
  const rdf = await abiHandler(context("/abi/latitude", {accept: "text/turtle"}));
  assert.equal(rdf.status, 303);
  assert.equal(rdf.headers.get("Location"), `${ORIGIN}/ontologies/abi.ttl`);
});

test("legacy /abi/Continuant/... URL: 301 after the IRI lookup misses", async () => {
  const res = await abiHandler(context("/abi/Continuant/Agent/"));
  assert.equal(res.status, 301);
  assert.equal(res.headers.get("Location"), `${ORIGIN}/abi/agent`);
  assert.equal(res.headers.get("X-Content-Type-Options"), "nosniff");
});

test("doc page /abi/{slug}: next(), with security headers", async () => {
  const ctx = context("/abi/has-backing-data-source", {accept: "text/turtle"});
  const res = await abiHandler(ctx);
  assert.equal(res.status, 200);
  assert.equal(ctx.calls.next, 1);
  assert.equal(res.headers.get("X-Content-Type-Options"), "nosniff");
  assert.equal(res.headers.get("Location"), null);
});

test("other namespaces without a legacy lookup, and non-GET methods", async () => {
  const res = await iri.handleIri(context("/x/XOntology", {accept: "text/turtle"}));
  assert.equal(res.headers.get("Location"), `${ORIGIN}/ontologies/applications.ttl`);
  const unknown = context("/x/Nope");
  assert.equal((await iri.handleIri(unknown)).status, 200);
  assert.equal(unknown.calls.next, 1);
  const post = context("/abi/hasBackingDataSource", {method: "POST"});
  await abiHandler(post);
  assert.equal(post.calls.next, 1);
});

test("iri-map.json is fetched once per isolate; a failed fetch is retried", async () => {
  iri.resetIriMapCache();
  const failing = context("/abi/hasBackingDataSource", {assets: null});
  assert.equal((await abiHandler(failing)).status, 200); // no map: falls through
  const first = context("/abi/hasBackingDataSource");
  assert.equal((await abiHandler(first)).status, 303);
  assert.equal(first.calls.assets, 1);
  const second = context("/abi/hasBackingDataSource");
  await abiHandler(second);
  assert.equal(second.calls.assets, 0);
});
