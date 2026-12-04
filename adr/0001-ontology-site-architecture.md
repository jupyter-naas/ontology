# ADR 0001: ontology.naas.ai target architecture and URL scheme

- **Status:** Accepted. Applied by EPIC #1, merged into `main` in #38 (2026-12-04). The open questions below were settled with their defaults.
- **Date:** 2026-12-02
- **Deciders:** ontology.naas.ai maintainers (approval of this ADR's PR is the human gate of #3)
- **Part of:** EPIC #1. Applied by #4 (generator), #5 (design tokens), #6 (clean URLs and redirects), #10 (metadata), #11 (JSON-LD), #12 (indexing) and #14 (dereferenceable IRIs).

## How to read this ADR

Each decision has a **recommended default**, marked **[DEFAULT]**. Downstream issues apply the default unless a maintainer overrides it while reviewing this ADR. Questions that are still open are listed in [Open questions](#open-questions), each with the default to use while it stays open.

## Context

### Two sites, two rendering models

| | docs.naas.ai | ontology.naas.ai |
|---|---|---|
| Stack | Vite + React SPA + Tailwind | Docusaurus 3.8.1, classic theme |
| Hosting | Cloudflare **Worker with static assets** (`wrangler.jsonc`, custom domain `docs.naas.ai`) | Cloudflare **Pages** |
| HTML shipped | `<head>` pre-rendered per route (title, description, canonical, JSON-LD); `<body>` is `<div id="root"></div>`, so the content needs JavaScript | Full HTML for every page |
| Trailing slash | None (`https://docs.naas.ai/architecture/ontology-system`) | Canonical has one, sitemap does not |
| Brand | `<title>… \| Naas Docs</title>`, `og:site_name` = `Naas`, `twitter:site` = `@naasailife` | `NaasAI Ontology` in the config, "Naas Docs" elsewhere |

Search engines render JavaScript late and only partly, and most AI crawlers don't run it at all. For ~1,440 reference pages, shipping complete static HTML matters more than sharing a runtime with docs.naas.ai.

### Audit findings this ADR must answer (from #1)

- 1,414 of the 1,441 sitemap URLs contain capitals and/or `%20`, e.g. `/cco/Continuant/Generically%20dependent%20continuant/Information%20content%20entity/`. Every legacy class URL encodes the full class hierarchy, so it changes whenever a class gets a new parent.
- The canonical tag (unencoded spaces, trailing slash) and the sitemap (no trailing slash) disagree.
- 8,984 links point to `http://ontology.naas.ai/abi/...` IRIs, and all of them return 404.
- The brand name varies between "NaasAI Ontology" and "Naas Docs".
- The pages were copied from `abi/docs/ontology/reference`, which was deleted from abi on 2026-03-04. The source of truth is now the `.ttl` files in `jupyter-naas/abi`, which #4 turns into pages.

### Facts checked while writing this ADR (2026-12-02)

- **Legacy URL inventory** (`https://ontology.naas.ai/sitemap.xml`, 1,441 URLs): `cco` 1,310, `abi` 64, `bfo` 31, `applications` 13, `category` 8, other sections 15. All hierarchical class URLs sit under six prefixes: `/{abi,bfo,cco}/{Continuant,Occurrent}/`.
- **No label collisions today**: slugifying the current page titles with the algorithm below gives 0 collisions inside an ontology and 0 across ontologies. The collision rule is therefore a safety net, not something the first release hits.
- **IRI namespaces under `ontology.naas.ai`** found in the abi `.ttl` files: `/abi/` (classes, properties, plus sub-namespaces such as `/abi/Person/…`, `/abi/Organization/…`, `/abi/cache/…`), and also `/people/`, `/personnel/` and `/graph/`. Some IRI local names are lowercase kebab-case (`/abi/Organization/axa`), so they look exactly like doc slugs.
- **http → https**: `http://ontology.naas.ai/...` already answers `301` to `https://` (zone setting). No change needed.
- **Cloudflare Pages limits** ([redirects docs](https://developers.cloudflare.com/pages/configuration/redirects/)):
  - `_redirects` holds at most **2,000 static + 100 dynamic** rules;
  - `_redirects` and `_headers` are **not applied to requests served by a Pages Function**;
  - with a `functions/` directory, every request invokes the Function unless `_routes.json` narrows it, and Function requests count against the Workers quota (static requests are free).
- **docs.naas.ai design tokens** (read from `/assets/index-*.css`): `--radius: 0rem`; dark `--background: 240 4% 11%`, `--primary: 148 67% 57%`; light `--background: 0 0% 100%`, `--primary: 161 94% 30%`; `--code-bg` `#0f0f12` (dark) / `#18181b` (light). Body font is `Inter` (loaded from Google Fonts), code font `JetBrains Mono`, wordmark `Comfortaa`. Note: JetBrains Mono is declared but **not loaded** (no `@font-face`, no font link), so visitors who don't have it installed get `ui-monospace`.
- **docs.naas.ai source repo**: `jupyter-naas/zen` (private), path `src/external/naasai/apps/naas_docs/`. Reusable parts: `src/index.css` (tokens), `tailwind.config.ts`, and `src/components/{DocsTopNav,Footer,DocsSidebar,DocsToc,ProductSwitcher,SearchPalette,PageChrome,DocTitle}.tsx`. The public `jupyter-naas/docs` repo is the old Docusaurus site (last push 2025-09-01) and is **not** the source of the current docs.naas.ai.

## Decisions

### D1. Stack and domain

#### Options

| | Option | Pros | Cons |
|---|---|---|---|
| 1 | **Keep Docusaurus on `ontology.naas.ai`, restyle it to match docs.naas.ai** (tokens, fonts, swizzled navbar, footer and doc page) | Full static HTML for every page, the best case for SEO and AI crawlers. Keeps Docusaurus features (sitemap, sidebars, search plugins, MDX, `last_update`). No change to the docs.naas.ai codebase. Moderate cost: CSS + a few swizzled components. Each site deploys on its own. | Two codebases share one look, so the design can drift unless tokens are shared (see Q5). Authority is split across two subdomains (mitigated by cross-linking, #16). |
| 2 | Merge into docs.naas.ai (`docs.naas.ai/ontology/...`) | One domain, one design system, consolidated authority. | The SPA would need body pre-rendering (SSG) first. ~1,440 pages to migrate into a private repo. The ontology build (Python generator, `.ttl` export, IRI dereferencing) would be coupled to the docs release cycle. Every IRI `http://ontology.naas.ai/...` must keep resolving anyway, so the ontology host doesn't go away. |
| 3 | Hybrid: serve the Docusaurus build under `docs.naas.ai/ontology` | One public domain, static HTML kept. | docs.naas.ai is a Worker on a **custom domain**, so a separate route on that hostname doesn't take precedence; the docs Worker would have to proxy `/ontology/*` (service binding or `fetch`). Two deployables behind one hostname: harder previews, shared `robots.txt` / sitemap index / headers, and `baseUrl: /ontology/` changes every URL again. The IRI host still has to stay on `ontology.naas.ai`. |

#### Decision

**[DEFAULT] Option 1.** Docusaurus 3.x stays, served at **`https://ontology.naas.ai`** on Cloudflare Pages.

- Canonical origin: `https://ontology.naas.ai` (https, no `www`).
- Restyling (#5, #7, #8) reuses the docs.naas.ai tokens and copies the look of its components into Docusaurus swizzles. It does not import React components from the private repo at build time.
- Option 2 can be reconsidered later: the URL scheme below is chosen so the paths under `/{ontology}/{slug}` could be moved to `docs.naas.ai/ontology/{ontology}/{slug}` with a single prefix redirect.

### D2. Brand name

**[DEFAULT]** The product is called **"Naas Ontology"** everywhere. "NaasAI Ontology" and "Naas Docs" are no longer used on this site.

| Field | Value |
|---|---|
| Docusaurus `title` | `Naas Ontology` |
| `<title>` template | `{page title} \| Naas Ontology`. For a term page, `{page title}` is `{Label} ({ONTOLOGY})`, e.g. `Information content entity (CCO) \| Naas Ontology` (#10 owns the exact template). |
| Navbar wordmark | `naas / Ontology`, in the same style as `naas / Documentation` on docs.naas.ai |
| `og:site_name` | `Naas` (same as docs.naas.ai) |
| `twitter:site` | `@naasailife` (same as docs.naas.ai) |
| JSON-LD `WebSite.name` | `Naas Ontology`; `publisher` is the same `Organization` node as docs.naas.ai |

### D3. URL scheme

#### Options

| | Option | Pros | Cons |
|---|---|---|---|
| A | Keep the hierarchy path, cleaned up: `/cco/continuant/generically-dependent-continuant/information-content-entity` | Readable hierarchy in the URL. | URL changes whenever a class gets a new parent or BFO is re-aligned. Long URLs. A class with several parents has no single natural path. |
| B | **Flat per ontology: `/{ontology}/{slug}`**, e.g. `/cco/information-content-entity` | Short and stable: only a label change moves it, and that is redirected (see D5). One page per term. The hierarchy is still shown in the breadcrumb and in JSON-LD. | Needs a collision rule within an ontology (D5). |
| C | Opaque id: `/cco/ont00000958` or `/bfo/BFO_0000031` | Never changes. | No keywords in the URL, unreadable when shared. |

#### Decision

**[DEFAULT] Option B.**

- **Term pages** (classes and properties): `/{ontology}/{slug}`.
- **Ontology landing pages**: `/{ontology}`, e.g. `/cco`.
- **Other content** (guides, patterns, essentials, reference) keeps its current, already clean paths: `/guides/modeling-conventions`, `/design-patterns/...`, `/ontology-essentials/...`, `/reference/...`.
- **The hierarchy is not in the URL.** It is rendered in the breadcrumb and in `BreadcrumbList` JSON-LD (#11). The breadcrumb follows the term's primary parent (its first `rdfs:subClassOf` named class in IRI order), and every item links to that parent's own page.
- **A term has exactly one page**, in the ontology that defines it. CCO pages link to BFO terms at `/bfo/...`; no duplicate BFO pages appear under `/cco/`. This removes the current duplication where BFO classes are listed under `/cco/Continuant/...` and `/abi/Continuant/...`.
- Individuals (named instances such as `abi/Organization/axa`) don't get pages in the first release (see Q3).

#### Ontology keys (`{ontology}` segment)

The generator (#4) assigns each term to **one** ontology key, based on the abi module that declares it (the `.ttl` file containing `<iri> a owl:Class` or `a owl:ObjectProperty` / `owl:DatatypeProperty` / `owl:AnnotationProperty`):

| Key | Declared in (paths in `jupyter-naas/abi`) | Typical IRI namespace |
|---|---|---|
| `bfo` | `libs/naas-abi-core/naas_abi_core/modules/bfo/**` | `http://purl.obolibrary.org/obo/BFO_` |
| `cco` | `libs/naas-abi-core/naas_abi_core/modules/cco/**` | `https://www.commoncoreontologies.org/` |
| `abi` | `libs/naas-abi/naas_abi/ontologies/**` (excluding `queries/` and `sandbox/`) | `http://ontology.naas.ai/abi/` |
| `applications` | `libs/naas-abi-marketplace*/**/ontologies/*Ontology.ttl` | mixed |

Rules:

- If a term is declared in several modules, the first module in the order `bfo`, `cco`, `abi`, `applications` wins. Inside one key, the first `.ttl` file in byte-wise path order wins.
- A term that is only **referenced** (never declared) gets no page. It is linked to its external IRI.
- The mapping lives in a generator config file (e.g. `generator/ontologies.yaml`, owned by #4), not in code.
- Ontology keys are lowercase ASCII `[a-z0-9-]+` and never change once published.

#### Reserved first path segments

These can never be used as an ontology key, so the generator fails the build if a key would use one:
`guides`, `design-patterns`, `ontology-essentials`, `reference`, `search`, `category`, `blog`, `ontologies` (published `.ttl` files, #14), `assets`, `img`, `people`, `personnel`, `graph` (IRI namespaces), plus any first-segment path that Docusaurus or Cloudflare emits (`404`, `sitemap.xml`, `robots.txt`, `llms.txt`, `_redirects`, `_headers`, `_routes.json`).

`abi` is both an ontology key and an IRI namespace. D7 explains how they coexist.

### D4. Trailing slash and case

**[DEFAULT]**

- Docusaurus `trailingSlash: false` (set explicitly in `site/config/routing.js`, #6). The build emits `/cco/information-content-entity.html`, which Pages serves at `/cco/information-content-entity`. This matches docs.naas.ai, which uses no trailing slash either.
- Every generated URL is **lowercase ASCII**, made only of `[a-z0-9-]` segments separated by `/`, with no `.html`, no trailing slash, and no percent-encoding.
- Canonical, sitemap `<loc>`, `og:url`, JSON-LD `@id`/`url`, internal links and `iri-map.json` all use **exactly** this form, as an absolute `https://ontology.naas.ai/...` URL where an absolute URL is expected.
- The site root is `https://ontology.naas.ai/` (the root is the only URL with a slash).
- Pages answers `/x/` with a redirect to `/x` for an `.html` asset. #6 checks this on the preview, and adds explicit rules if it doesn't.

### D5. Slug algorithm and collisions

#### Slug function (`generator/slugs.py`, #6)

Input: the term's **label**, chosen in this order:
1. `rdfs:label` with language `en`, else with no language tag;
2. else `skos:prefLabel` with the same language rule;
3. else the IRI local name (the part after the last `#` or `/`), split at camelCase boundaries (`AIAgent` → `AI Agent`, `hasBackingDataSource` → `has Backing Data Source`) and at `_`.

If a source holds several candidate values, take the smallest by Unicode code point after NFC normalisation, so the choice is deterministic.

Steps:

1. Unicode **NFKD**, then drop combining marks and every non-ASCII character (ASCII fold): `Café` → `Cafe`.
2. Delete apostrophes (`'`, `’`): `Person's role` → `Persons role`.
3. Lowercase.
4. Replace every run of characters outside `[a-z0-9]` with a single `-`.
5. Trim leading and trailing `-`.
6. If the result is longer than **80** characters, cut it at the last `-` at or before position 80.
7. If the result is empty, apply steps 1-6 to the camelCase-split local name. If that is empty too, use `term-{h6}`, where `h6` is the first 6 hex digits of `sha256(IRI)`.
8. The slug `index` is reserved. A term that would get it is handled as a collision.

Examples:

| Label | Slug |
|---|---|
| `Information Content Entity` | `information-content-entity` |
| `generically dependent continuant` | `generically-dependent-continuant` |
| `has_part` | `has-part` |
| `ICE (CCO)` | `ice-cco` |
| `Café ownership` | `cafe-ownership` |
| `Person's role` | `persons-role` |
| *(no label)*, local name `hasBackingDataSource` | `has-backing-data-source` |

#### Collision rule (within one ontology key)

Two terms collide when they get the same slug in the same ontology key. This includes labels that differ only in case or punctuation. Slugs in **different** ontology keys never collide (`/bfo/x` and `/cco/x` can both exist).

**Slug lock.** Published slugs never move because of a new term. The generator reads and writes a committed lockfile, **`generator/slugs.lock.json`** (IRI → slug, sorted by IRI):

```json
{
  "https://www.commoncoreontologies.org/ont00000958": {
    "ontology": "cco",
    "slug": "information-content-entity",
    "previous": []
  }
}
```

Algorithm for each run:

1. Terms already in the lock keep their slug, **unless their label changed**. In that case the new slug is computed, the old one is appended to `previous`, and a 301 from the old URL is emitted (D6).
2. For every new term (or every term whose label changed), compute the base slug. Terms that would get the same slug as each other, or as a slug already in the lock, form a collision group.
3. Inside a group, already-locked terms keep their slug. The **new** members are disambiguated with the first suffix below that makes every slug unique in the ontology key:
   1. **kind**: `-class`, `-property`, `-individual`, if the members' kinds differ;
   2. **module** (only in `applications`): `-{module-key}`, e.g. `repository-github`;
   3. **hash**: `-{h6}`, the first 6 hex digits of `sha256(IRI)`.

   The same step is applied to all new members of the group, so the result doesn't depend on the order in which the terms are read.
4. A term removed from abi stays in the lock with `"removed": true`, and its URL is redirected (see Q4).

This makes the output deterministic for a given (abi SHA, lockfile) pair, as #4 requires. The first generation run creates the lockfile, and #6 commits it.

### D6. Legacy URL redirects

#### Constraint

The legacy set is 1,441 URLs, and 1,414 class URLs plus 8 `/category/*` pages change. Covering both the slash and no-slash forms needs ~2,850 rules, **more than the 2,000 static rules** a `_redirects` file can hold.

#### Options

| | Option | Pros | Cons |
|---|---|---|---|
| a | Everything in `_redirects` | No code. | Doesn't fit: ~2,850 rules > 2,000. |
| b | Cloudflare Bulk Redirects | Large limits. | Configured outside the repo, which needs a Cloudflare settings change (out of scope for agents). Not versioned with the site. |
| c | **Pages Function for the hierarchical legacy prefixes + `_redirects` for the rest** | One normalised lookup covers every variant (slash or not, `%20` or literal space, case). No rule limit. The Function only runs on legacy prefixes, so new pages stay free static requests. | Needs a small Function and a `_routes.json`. |

#### Decision

**[DEFAULT] Option c.**

**Single source of truth.** `generator/redirects.py` (#6) writes **`site/static/legacy-redirects.json`**: a flat, sorted JSON object mapping a *normalised legacy path* to a *new path*.

```json
{
  "/cco/continuant/generically dependent continuant/information content entity": "/cco/information-content-entity",
  "/cco/continuant/generically dependent continuant": "/bfo/generically-dependent-continuant"
}
```

**Normalisation** (the same in Python and JavaScript): percent-decode the path once, lowercase it, collapse repeated `/`, strip one trailing `/` (except for the root), and drop the query string and fragment. Using the lowercased path as the key means a case-only variant still finds its target.

**Targets.**
- A legacy class page redirects to the term's page in its **defining** ontology. So `/cco/Continuant` goes to `/bfo/continuant`, and `/abi/Continuant/...` pages for BFO classes go to `/bfo/...`.
- A legacy folder index without a matching term goes to the ontology landing page.
- `/category/{x}` goes to the matching section landing page (`/category/cco` → `/cco`).
- `/markdown-page` goes to `/`.
- Every target must be a page that exists in the build. The generator fails otherwise.

**Serving.**
1. `site/static/_redirects` (#6) holds the legacy URLs **outside** the hierarchical prefixes (`/applications/{X}`, `/category/*`, `/markdown-page`), in both the slash and no-slash forms, all with status `301`. That is well under 100 lines.
2. A Pages Function handles `/{abi,bfo,cco}/{Continuant,Occurrent}` and everything below them: it looks up the normalised path in `legacy-redirects.json` and answers **`301`** with an absolute `Location`, or falls through to `context.next()` (static asset or 404).
3. `_routes.json` only includes those 12 patterns (`/{abi,bfo,cco}/{Continuant,Occurrent}` and `.../*`) plus the IRI namespaces from D7. Everything else is excluded.
4. A redirect is always a **single hop** to a URL that returns `200` (#6's `scripts/check-redirects.mjs` checks this).

**Format of `_redirects`.** One rule per line, `{source} {absolute-or-root-relative target} 301`, sources percent-encoded exactly as browsers send them (`%20`), sorted byte-wise, static rules only, with a generated header comment stating the abi SHA.

**Ownership impact.** #6 currently owns `site/static/_redirects` but not `functions/**`, which #14 owns. **[DEFAULT]** #6 adds `functions/_lib/legacy.js` (the lookup and normalisation) and the legacy route files `functions/{bfo,cco}/[[path]].js`. #14 owns `functions/abi/[[path]].js` and the IRI namespaces, and calls `functions/_lib/legacy.js` for `/abi/Continuant/...` and `/abi/Occurrent/...` paths. The orchestrator should update the **Owns** lists of #6 and #14 accordingly (see Q6).

**Future renames** (label changes, D5) are added to the same `legacy-redirects.json` from `slugs.lock.json`'s `previous` entries. New-style `/{ontology}/{old-slug}` paths are emitted into `_redirects` as static rules, except under `/abi/`: that prefix is a Function route (D7), so `_redirects` doesn't apply there, and the `abi` Function serves those renames from `legacy-redirects.json`.

### D7. IRI dereferencing and redirect status

#### Options

| | Status | Pros | Cons |
|---|---|---|---|
| i | **303 See Other** from IRI to document | The W3C [Cool URIs for the Semantic Web](https://www.w3.org/TR/cooluris/) convention for slash namespaces: the IRI names a concept (a non-information resource), and the page is a document *about* it. Linked-data tools expect it. | Search engines treat 303 like a temporary redirect: weak or no link-equity transfer. |
| ii | 301 Moved Permanently | Passes link equity. | Semantically wrong: it says the concept *is* the HTML page. Clients may cache it permanently and skip content negotiation. |

#### Decision

**[DEFAULT] 303 for IRIs; 301 only for legacy document URLs (D6).**

The SEO cost of 303 is small, because the site no longer links to IRIs: the generator (#4) builds internal links straight to `/{ontology}/{slug}`. IRIs are shown as text (with a copy button). The 8,984 IRI links of today disappear. External links to IRIs still resolve; they just pass less equity.

Behaviour of `functions/abi/[[path]].js` and of the other namespaces (#14):

| Request | Response |
|---|---|
| `GET /abi/{local}` with `Accept: text/html` (or `*/*`, or no `Accept`) | `303`, `Location: https://ontology.naas.ai/{ontology}/{slug}` (from `iri-map.json`), `Vary: Accept` |
| `GET /abi/{local}` with `Accept: text/turtle` | `303` to `/ontologies/{module}.ttl` (the module's `.ttl` file), `Vary: Accept` |
| `GET /abi/{local}` with `Accept: application/rdf+xml` | `303` to `/ontologies/{module}.rdf` if #14 publishes RDF/XML, else `406` |
| Path is a doc page (`/abi/{slug}` exists in the build) and not an IRI | `context.next()`: the static page |
| Path is a legacy `/abi/{Continuant,Occurrent}/...` URL | `301` via `functions/_lib/legacy.js` |
| None of the above | `context.next()`, which gives the 404 page |

Lookup order: **exact, case-sensitive IRI path** in `iri-map.json`, then the legacy map, then `next()`.

**`abi` namespace overlap.** The ABI ontology's doc pages and its IRIs share the `/abi/` prefix. To keep the routing unambiguous, the generator **fails the build** if any doc path equals an IRI path in `iri-map.json` (compared without a trailing slash). Doc slugs are lowercase kebab-case and ABI class and property local names are PascalCase or camelCase, so this shouldn't happen in practice. If it does, the doc page is treated as a collision and gets a D5 suffix. The IRI never changes.

`iri-map.json` (written by #14's `generator/iri_map.py` into `site/static/iri-map.json`): `{ "<IRI path, e.g. /abi/hasBackingDataSource>": { "page": "/abi/has-backing-data-source", "ttl": "/ontologies/abi.ttl" } }`, sorted by key, only for IRIs in the `ontology.naas.ai` namespaces.

The `http://` → `https://` hop stays in front of the Function (zone setting). So an `http` IRI takes two hops, `301` then `303`, which is acceptable for linked-data clients.

### D8. Design system reuse

**[DEFAULT]**

- Tokens are **copied** from `jupyter-naas/zen:src/external/naasai/apps/naas_docs/src/index.css` into `site/src/css/` (#5), with a header comment giving the source path and the commit SHA they were copied from. They are mapped onto `--ifm-*` variables for both themes, with `--ifm-global-radius: 0`.
- Fonts are **self-hosted** (`@fontsource/inter`, `@fontsource/jetbrains-mono`, and `@fontsource/comfortaa` for the wordmark), with `font-display: swap` and no request to Google Fonts. That is stricter than docs.naas.ai, which loads Inter from Google Fonts and never loads JetBrains Mono.
- Navbar, footer, doc header and sidebar are Docusaurus **swizzles** (#7, #8) that reproduce the markup and classes of `DocsTopNav.tsx`, `Footer.tsx`, `DocTitle.tsx` and `DocsSidebar.tsx`. They don't import from the private repo.
- A shared tokens package between the two repos is desirable but **not** part of this EPIC (Q5).

## Consequences

### Positive

- Every page stays fully server-rendered HTML, readable by search engines and AI crawlers without JavaScript.
- URLs are short, lowercase and stable. A class getting a new parent no longer changes its URL, and label changes and collisions are redirected through the lockfile.
- Canonical, sitemap, `og:url`, JSON-LD and internal links share one URL form, which fixes the slash and encoding mismatch.
- One page per term, in its defining ontology, removes the duplicate BFO pages under `/cco/` and `/abi/`.
- IRIs in `ontology.naas.ai` namespaces resolve for both browsers and RDF clients.
- One brand name, "Naas Ontology", matches the docs.naas.ai conventions (`og:site_name` "Naas", `@naasailife`).

### Negative and costs

- The site keeps its own codebase. The design may drift from docs.naas.ai until tokens are shared (Q5).
- Pages Functions appear on the site. Requests to legacy prefixes and IRI namespaces count against the Workers request quota, and `_headers` don't apply to Function responses, so #14 must set security headers itself.
- New committed state, `generator/slugs.lock.json`, must be updated in the same PR as any abi bump that adds or renames terms.
- All ~1,414 legacy class URLs change once. Search engines will take weeks to re-index them; #12 should submit the new sitemap and keep the legacy one available to Search Console for the transition.
- 303 passes less link equity than 301 for external links to IRIs.

### Follow-ups for downstream issues

| Issue | Applies |
|---|---|
| #4 | Ontology keys and module mapping (D3); labels and term kinds feed D5; internal links go to `/{ontology}/{slug}`, never to IRIs (D7); breadcrumb data uses the primary parent (D3). |
| #5 | Tokens, fonts and radius (D8). |
| #6 | `slugs.py` (D5), `slugs.lock.json`, `trailingSlash: false` (D4), `legacy-redirects.json` + `_redirects` + legacy Function (D6). Owns list needs updating (Q6). |
| #7 | Wordmark `naas / Ontology` (D2), swizzles (D8). |
| #10 | `<title>` template, `og:site_name`, `twitter:site` (D2); canonical form (D4). |
| #11 | `WebSite.name` = "Naas Ontology" (D2); `BreadcrumbList` follows the primary parent (D3); URLs in the D4 form. |
| #12 | Sitemap only lists D4-form URLs, without `/category/*`, `/search` or `/markdown-page`; `_routes.json` exclusions keep `robots.txt`, `sitemap.xml` and `llms.txt` static. |
| #14 | 303 and content negotiation (D7), `iri-map.json` format, collision guard between doc paths and IRI paths. |

## Open questions

Each has the default that downstream issues apply while it stays open.

1. **Stack (D1).** Do maintainers accept that ontology.naas.ai stays a separate Docusaurus site, rather than moving under `docs.naas.ai/ontology`? *Default: yes, Option 1.*
2. **IRI redirect status (D7).** 303 (linked-data convention) or 301 (SEO)? *Default: 303 for IRIs, 301 for legacy document URLs.*
3. **Individuals.** Should named individuals (e.g. `abi/Organization/axa`, `abi/Person/alice-dupont`) get pages, or are they example data? *Default: no pages; their IRIs 303 to their class's page if #14 can find the class, else 404.*
4. **Removed terms.** Where should the URL of a term removed from abi go? *Default: 301 to the closest surviving parent class page; if none, to the ontology landing page. Never a 404 for a URL that was published.*
5. **Shared tokens.** Should docs.naas.ai and ontology.naas.ai share a tokens package (e.g. a public `@naas/tokens` npm package or a CSS file published by docs.naas.ai)? This would mean publishing a file from the private `jupyter-naas/zen` repo. *Default: copy the tokens with a source SHA comment (D8) and revisit after the EPIC.*
6. **Ownership of `functions/**`.** Who owns the legacy redirect Function? *Default: #6 owns `functions/_lib/legacy.js` and `functions/{bfo,cco}/[[path]].js`, plus `generator/slugs.lock.json` and `site/static/legacy-redirects.json`; #14 owns `functions/abi/**` and the other IRI namespaces. The orchestrator updates the Owns lists of #6 and #14.*
7. **Other IRI namespaces.** `http://ontology.naas.ai/people/`, `/personnel/` and `/graph/` also appear in abi `.ttl` files. Are they in scope for #14? *Default: yes for `/people/` and `/personnel/` when they are declared in the pinned `.ttl` set (same Function, same rules); `/graph/` IRIs name data graphs, not terms, and stay out of scope.*
8. **Property URLs.** Should properties share `/{ontology}/{slug}` with classes, or live under `/{ontology}/properties/{slug}`? *Default: shared namespace; a class/property collision is resolved with the `-property` / `-class` suffix (D5).*
9. **Hosting platform.** docs.naas.ai runs on Workers static assets, and Cloudflare now recommends Workers for new projects. Should ontology.naas.ai move from Pages to Workers? *Default: stay on Pages for this EPIC; the `_redirects` / Function design ports to Workers (`run_worker_first` on the same prefixes).*

## References

- EPIC #1 (audit), issues #4, #5, #6, #10, #11, #12, #14
- W3C, [Cool URIs for the Semantic Web](https://www.w3.org/TR/cooluris/)
- Cloudflare Pages, [Redirects](https://developers.cloudflare.com/pages/configuration/redirects/) and [Functions routing](https://developers.cloudflare.com/pages/functions/routing/)
- docs.naas.ai source: `jupyter-naas/zen`, `src/external/naasai/apps/naas_docs/` (private)
