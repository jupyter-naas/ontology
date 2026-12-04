#!/usr/bin/env node
// Check the legacy redirects (ADR 0001, D6) and the URL form (D4).
//
// Live mode: request every legacy URL of generator/legacy-sitemap.xml against a
// deployment (e.g. a Cloudflare Pages preview). Each URL must either answer 200
// (the page still exists at the same URL) or a single 301 to the target listed
// in site/static/legacy-redirects.json, which must itself answer 200.
//
//   node scripts/check-redirects.mjs --base https://<preview>.pages.dev [--variants]
//
//   --variants      also request, for every redirected URL, the other
//                   trailing-slash form and the lowercase form
//   --concurrency N parallel requests (default 8)
//   --limit N       only the first N legacy URLs (smoke test)
//
// Build mode (offline, no network): check ./build after `npm run build`.
// Every redirect target exists as a page, and for every page of the sitemap
// the canonical URL, og:url and JSON-LD url/@id equal the sitemap <loc>.
//
//   node scripts/check-redirects.mjs --build build
//
// Exits 1 on any failure.

import {existsSync, readFileSync} from "node:fs";
import {join, resolve} from "node:path";
import {fileURLToPath} from "node:url";

const ROOT = resolve(fileURLToPath(new URL("..", import.meta.url)));
const SITE_ORIGIN = "https://ontology.naas.ai";
// Paths served by the legacy Pages Functions (normalised form), see site/static/_routes.json.
const FUNCTION_ROUTE = /^\/(abi|bfo|cco)\/(continuant|occurrent)(\/|$)/;

const {normalise} = await import(
  "data:text/javascript," + encodeURIComponent(readFileSync(join(ROOT, "functions/_lib/legacy.js"), "utf8"))
);

function parseArgs(argv) {
  const args = {concurrency: 8, variants: false};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--base") args.base = argv[++i].replace(/\/+$/, "");
    else if (a === "--build") args.build = argv[++i];
    else if (a === "--variants") args.variants = true;
    else if (a === "--concurrency") args.concurrency = Number(argv[++i]);
    else if (a === "--limit") args.limit = Number(argv[++i]);
    else if (a === "--sitemap") args.sitemap = argv[++i];
    else throw new Error(`unknown argument ${a}`);
  }
  if (!args.base && !args.build) throw new Error("pass --base <url> or --build <dir>");
  return args;
}

const decodeXml = (s) =>
  s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, "&");
const locs = (xml) => [...xml.matchAll(/<loc>\s*([^<]+?)\s*<\/loc>/g)].map((m) => decodeXml(m[1]));

function readJson(path) {
  return JSON.parse(readFileSync(path, "utf8"));
}

// Static `_redirects` rules: source path -> target.
function readStaticRules(path) {
  const rules = new Map();
  for (const line of readFileSync(path, "utf8").split("\n")) {
    const t = line.trim();
    if (!t || t.startsWith("#")) continue;
    const [source, target] = t.split(/\s+/);
    rules.set(source, target);
  }
  return rules;
}

/** Expected target for a request path (as sent), or null if it should answer 200. */
function expected(path, map, rules) {
  if (rules.has(path)) return rules.get(path);
  const key = normalise(path);
  const target = key !== null ? map[key] : undefined;
  if (target === undefined || target === path) return null;
  // Only the Function routes use the normalised lookup; other paths need an exact static rule.
  return FUNCTION_ROUTE.test(key) ? target : null;
}

async function pool(items, size, fn) {
  const out = new Array(items.length);
  let next = 0;
  await Promise.all(
    Array.from({length: Math.min(size, items.length)}, async () => {
      while (next < items.length) {
        const i = next++;
        out[i] = await fn(items[i]);
      }
    }),
  );
  return out;
}

async function head(url) {
  for (let attempt = 0; ; attempt++) {
    try {
      const res = await fetch(url, {redirect: "manual", headers: {"User-Agent": "ontology-check-redirects"}});
      await res.arrayBuffer();
      return res;
    } catch (err) {
      if (attempt >= 2) throw err;
      await new Promise((r) => setTimeout(r, 500 * (attempt + 1)));
    }
  }
}

async function checkOne(base, path, target) {
  const url = base + path;
  const res = await head(url);
  if (target === null) {
    return res.status === 200
      ? {ok: true, kind: "200"}
      : {ok: false, path, msg: `expected 200, got ${res.status} ${res.headers.get("location") ?? ""}`};
  }
  if (res.status !== 301) {
    return {ok: false, path, msg: `expected 301 -> ${target}, got ${res.status} ${res.headers.get("location") ?? ""}`};
  }
  const location = new URL(res.headers.get("location"), url);
  if (location.origin !== new URL(base).origin || location.pathname !== target) {
    return {ok: false, path, msg: `301 to ${location.href}, expected ${target}`};
  }
  const final = await head(location.href);
  if (final.status !== 200) {
    return {ok: false, path, msg: `301 -> ${target} answers ${final.status} (not a single hop to a 200)`};
  }
  return {ok: true, kind: "301"};
}

function variantsOf(path) {
  const out = new Set();
  const toggled = path.endsWith("/") ? path.slice(0, -1) : `${path}/`;
  out.add(toggled);
  out.add(path.toLowerCase());
  out.add(toggled.toLowerCase());
  out.delete(path);
  out.delete("");
  return [...out];
}

async function live(args) {
  const map = readJson(join(ROOT, "site/static/legacy-redirects.json"));
  const rules = readStaticRules(join(ROOT, "site/static/_redirects"));
  let paths = locs(readFileSync(args.sitemap ?? join(ROOT, "generator/legacy-sitemap.xml"), "utf8")).map(
    (loc) => new URL(loc).pathname,
  );
  if (args.limit) paths = paths.slice(0, args.limit);
  const cases = paths.map((p) => ({path: p, target: expected(p, map, rules), variant: false}));
  if (args.variants) {
    for (const c of [...cases]) {
      if (c.target === null) continue;
      for (const v of variantsOf(c.path)) {
        // Function routes take any case and slash form; static rules list both slash forms.
        if (!FUNCTION_ROUTE.test(normalise(v) ?? "") && !rules.has(v)) continue;
        cases.push({path: v, target: expected(v, map, rules), variant: true});
      }
    }
  }
  const results = await pool(cases, args.concurrency, async (c) => {
    try {
      return {...(await checkOne(args.base, c.path, c.target)), variant: c.variant};
    } catch (err) {
      return {ok: false, path: c.path, msg: String(err), variant: c.variant};
    }
  });
  const summary = (filter) => {
    const rs = results.filter(filter);
    return {
      total: rs.length,
      "301 -> 200": rs.filter((r) => r.ok && r.kind === "301").length,
      "200 (unchanged)": rs.filter((r) => r.ok && r.kind === "200").length,
      failed: rs.filter((r) => !r.ok).length,
    };
  };
  console.log(`base: ${args.base}`);
  console.log("legacy sitemap URLs:", JSON.stringify(summary((r) => !r.variant)));
  if (args.variants) console.log("variants:", JSON.stringify(summary((r) => r.variant)));
  const failures = results.filter((r) => !r.ok);
  for (const f of failures.slice(0, 50)) console.log(`FAIL ${f.path}: ${f.msg}`);
  if (failures.length > 50) console.log(`... and ${failures.length - 50} more`);
  return failures.length === 0;
}

function pageFile(dir, path) {
  const candidates = path === "/" ? ["index.html"] : [`${path.slice(1)}.html`, `${path.slice(1)}/index.html`];
  return candidates.map((c) => join(dir, decodeURIComponent(c))).find((f) => existsSync(f)) ?? null;
}

function build(args) {
  const dir = resolve(args.build);
  const failures = [];
  const map = readJson(join(dir, "legacy-redirects.json"));
  const rules = readStaticRules(join(dir, "_redirects"));
  const targets = new Set([...Object.values(map), ...rules.values()]);
  for (const t of targets) if (!pageFile(dir, t)) failures.push(`redirect target without a page: ${t}`);
  for (const source of rules.keys()) {
    if (pageFile(dir, source) && !source.endsWith("/")) {
      console.log(`note: _redirects source also exists as a page (redirect wins): ${source}`);
    }
  }

  const sitemap = locs(readFileSync(join(dir, "sitemap.xml"), "utf8"));
  let checked = 0;
  for (const loc of sitemap) {
    const url = new URL(loc);
    if (url.origin !== SITE_ORIGIN) failures.push(`sitemap origin: ${loc}`);
    if (url.pathname !== "/" && (url.pathname.endsWith("/") || /[A-Z%]|\.html$/.test(url.pathname))) {
      failures.push(`sitemap URL not in the D4 form: ${loc}`);
    }
    const file = pageFile(dir, url.pathname);
    if (!file) {
      failures.push(`sitemap URL without a page: ${loc}`);
      continue;
    }
    const html = readFileSync(file, "utf8");
    const canonical = [...html.matchAll(/<link[^>]+rel="canonical"[^>]*>/g)].map((m) => m[0].match(/href="([^"]*)"/)?.[1]);
    const ogUrl = [...html.matchAll(/<meta[^>]+property="og:url"[^>]*>/g)].map((m) => m[0].match(/content="([^"]*)"/)?.[1]);
    if (canonical.length !== 1 || canonical[0] !== loc) failures.push(`canonical ${JSON.stringify(canonical)} != ${loc}`);
    if (ogUrl.length !== 1 || ogUrl[0] !== loc) failures.push(`og:url ${JSON.stringify(ogUrl)} != ${loc}`);
    for (const m of html.matchAll(/<script[^>]+application\/ld\+json[^>]*>([\s\S]*?)<\/script>/g)) {
      // The page's own node: url / @id values on this origin must use the sitemap form.
      for (const u of m[1].matchAll(/"(?:url|@id)"\s*:\s*"(https:\/\/ontology\.naas\.ai[^"#]*)/g)) {
        const p = new URL(u[1]).pathname;
        if (normalise(p) === normalise(url.pathname) && u[1] !== loc) failures.push(`JSON-LD ${u[1]} != ${loc}`);
      }
    }
    checked++;
  }
  console.log(
    `build: ${targets.size} redirect targets, ${Object.keys(map).length} legacy paths, ${rules.size} _redirects rules; ` +
      `${checked}/${sitemap.length} sitemap pages checked (canonical, og:url, JSON-LD)`,
  );
  for (const f of failures.slice(0, 50)) console.log(`FAIL ${f}`);
  if (failures.length > 50) console.log(`... and ${failures.length - 50} more`);
  return failures.length === 0;
}

const args = parseArgs(process.argv.slice(2));
const ok = args.build ? build(args) : await live(args);
process.exit(ok ? 0 : 1);
