# Naas Ontology

Source of [ontology.naas.ai](https://ontology.naas.ai): the documentation of the
ontologies used by ABI (Agentic Brain Infrastructure), grounded in BFO and the
Common Core Ontologies (CCO).

[![Node.js](https://img.shields.io/badge/Node.js-20-green.svg)](https://nodejs.org/)
[![Docusaurus](https://img.shields.io/badge/Docusaurus-3.10-blue.svg)](https://docusaurus.io/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**[ontology.naas.ai](https://ontology.naas.ai)** · **[docs.naas.ai](https://docs.naas.ai)** · **[ABI repository](https://github.com/jupyter-naas/abi)** · **[Community Slack](https://join.slack.com/t/naas-club/shared_invite/zt-1970s5rie-dXXkigAdEJYc~LPdQIEaLA)**

## Contents

- [What the site contains](#what-the-site-contains)
- [How it is built](#how-it-is-built)
- [Quick start](#quick-start)
- [Scripts](#scripts)
- [Project structure](#project-structure)
- [Deployment](#deployment)
- [Continuous integration](#continuous-integration)
- [Updating the ABI ontologies](#updating-the-abi-ontologies)
- [Contributing](#contributing)

## What the site contains

| Section | URL | Source |
|---|---|---|
| Ontology essentials: the four levels, the seven buckets, process routing | `/`, `/ontology-essentials/*` | hand-written, `site/docs/ontology-essentials/` |
| One page per term of BFO, CCO, ABI and the application ontologies | `/bfo/*`, `/cco/*`, `/abi/*`, `/applications/*` | **generated** from the ABI `.ttl` files |
| Design patterns, modeling guides, reference (prefixes, glossary) | `/design-patterns/*`, `/guides/*`, `/reference/*` | hand-written |

Term pages show the definition, the hierarchy as a diagram, the properties,
logical axioms, examples, related terms, where ABI uses the term and, for the
main terms, a hand-written modeling guide. Every page has its own title, description, Open Graph tags and JSON-LD,
and is listed in `sitemap.xml` and `llms.txt` when it is indexable.

URLs follow [ADR 0001](adr/0001-ontology-site-architecture.md):

- **Clean URLs.** `/{ontology}/{slug}`, lowercase, no trailing slash.
- **Legacy URLs.** The URLs of the previous site answer `301` to their new page (`site/static/_redirects`, plus a Pages Function for the old class hierarchy paths).
- **Dereferenceable IRIs.** IRIs in `ontology.naas.ai` namespaces (`http://ontology.naas.ai/abi/…`) resolve with a `303`, by content negotiation (`functions/`): to the term's page for a browser, to the module file in Turtle or RDF/XML for an RDF client.

## How it is built

```
abi.lock ──► generator/ (Python) ──► site/docs/{bfo,cco,abi,applications}/   ──► Docusaurus ──► build/ ──► Cloudflare Pages
 (pinned       reads the .ttl files,    site/src/data/ontology/ (JSON)            (site/)                    + functions/ (IRIs,
  abi SHA)     merges content/overrides   (build output, git-ignored)                                          legacy redirects)
```

- **Generator** (`generator/`, [README](generator/README.md)): fetches the `.ttl` files of the ABI revision pinned in `abi.lock` and writes one MDX page and one JSON file per term. Its output is never committed.
- **Hand-written additions** to term pages live in `content/overrides/` ([README](content/README.md)).
- **Site** (`site/`): Docusaurus 3 with Rspack. The header, footer and design tokens follow docs.naas.ai. Diagrams are React Flow components (`OntologyGraph`, `SevenBuckets`); see [`site/docs/_diagrams.md`](site/docs/_diagrams.md) before adding one. Search is Algolia DocSearch.
- **Pages Functions** (`functions/`): IRI dereferencing and the legacy redirects that `_redirects` can't express.

## Quick start

Requirements:

- **Node.js 20**: `nvm use` reads `.nvmrc`.
- **Python ≥ 3.9** with pip, and **git**: the generator needs them. Its Python dependencies go into `.cache/pydeps`, with no virtualenv and no system-wide install.

```bash
git clone https://github.com/jupyter-naas/ontology.git
cd ontology
npm ci && (cd site && npm ci)
npm start                  # generate the term pages, then dev server on http://localhost:3004
```

Production build, exactly as Cloudflare Pages and CI run it:

```bash
npm ci && npm run build    # generator tests + generate + docusaurus build, output in ./build
npm run serve              # serve the production build locally
```

`ALGOLIA_ADMIN_API_KEY` is not needed to build: without it the search index
push is skipped. Don't set it locally unless you mean to overwrite the
production search index.

## Scripts

From the repository root:

| Command | What it does |
|---|---|
| `npm start` | Generates the term pages, then starts the dev server (port 3004, hot reload) |
| `npm run build` | Generator tests, generation, `docusaurus build`, copy to `./build` (what Cloudflare Pages runs) |
| `npm run serve` | Serves the last production build |
| `npm run generate` | Generation only (`scripts/generate.sh`) |
| `npm run test:generator` | Generator unit tests (Python `unittest`) |
| `npm run test:functions` | IRI dereferencing tests (`node --test`) |
| `npm run check:redirects -- --base <url>` | Checks every legacy URL against a deployment (e.g. a preview): one `301` to the right page, or `200` |

In `site/`: `npm start` (dev server only, no generation), `npm run build`,
`npm run clear` (Docusaurus cache), `npm test` (site plugin tests).

`docker compose up` runs the dev server in a `node:20` container on port 3004.
It doesn't run the generator: run `npm run generate` on the host first.

## Project structure

```
ontology/
├── README.md  AGENTS.md  LICENSE
├── package.json            # root scripts (build = generate + site build)
├── abi.lock                # pinned jupyter-naas/abi revision used by the generator
├── adr/                    # architecture decision records
├── generator/              # Python generator: abi .ttl -> MDX pages, JSON, redirects, llms.txt
├── content/overrides/      # hand-written sections merged into generated term pages
├── scripts/                # generate.sh, check-redirects.mjs
├── functions/              # Cloudflare Pages Functions: IRI dereferencing, legacy redirects
├── lighthouserc.json       # Lighthouse CI pages and score thresholds
├── lychee.toml             # link checker settings
├── .github/                # workflows, pull request template
└── site/                   # Docusaurus application
    ├── docusaurus.config.js    # aggregator of site/config/* (one module per concern)
    ├── config/                 # theme, navbar, footer, seo, sitemap, routing, search...
    ├── docs/                   # ontology-essentials, design-patterns, guides, reference (hand-written)
    │                           # bfo, cco, abi, applications (generated, git-ignored except index.md)
    ├── plugins/                # algolia-index, large-route-table, trim-docs-props
    ├── src/components/         # OntologyGraph, OntologyClass, OntologyLayers, SevenBuckets, JsonLd, RelatedDocs
    ├── src/theme/              # swizzles: Navbar, Footer, DocItem, DocBreadcrumbs, AnnouncementBar
    └── static/                 # _redirects, _routes.json, robots.txt, llms.txt, images
```

## Deployment

The site is hosted on **Cloudflare Pages**, not GitHub Pages (`npm run deploy` is unused).

| Setting | Value |
|---|---|
| Project | Cloudflare Pages, connected to `jupyter-naas/ontology` |
| Production | `main` → [ontology.naas.ai](https://ontology.naas.ai) |
| Previews | every other pushed branch, at `<branch>.ontology-f2a.pages.dev` (slashes become dashes) |
| Root directory | repository root |
| Build command | `npm run build` |
| Output directory | `build` |
| Node version | 20 (`.nvmrc`) |

| Environment variable | Notes |
|---|---|
| `ALGOLIA_ADMIN_API_KEY` | Admin key the `algolia-index` plugin uses after the build to push the pages to the `ontology.naas.ai` Algolia index. A secret, set for production only. When it is missing, indexing is skipped and the build still succeeds. Never commit it. |

**Skipping a Cloudflare build.** Cloudflare doesn't build a push whose last
commit message contains `[CF-Pages-Skip]`. It looks at the whole message, body
included. When you squash-merge, remove the marker from the squash body as
well, or the merge itself won't be deployed. Don't use `[skip ci]`: it also
skips the GitHub Actions checks.

## Continuous integration

| Workflow | Runs on | Checks |
|---|---|---|
| `ci.yml`: Build site | PRs and pushes to `main` and `epic/**` | `npm ci`, `npm run build` (generator tests included), site plugin tests |
| `lighthouse.yml` | PRs to `main` and `epic/**` | Lighthouse CI on the pages of `lighthouserc.json`, desktop and mobile (mobile performance only warns: runner speed varies too much), and axe accessibility checks in light and dark themes (`a11y.yml`) |
| `links.yml`: Internal links | PRs that touch the site, the generator or the scripts | lychee, offline, on the built site |
| `links-weekly.yml`: External links | Mondays 05:17 UTC | lychee on external links; opens or updates an issue when links break |

Changes limited to root-level `*.md` files, `adr/**`, `LICENSE` or the pull
request template don't run `ci.yml` or `lighthouse.yml`. `npm run build`
fails on broken internal links (`site/config/build.js`).

## Updating the ABI ontologies

1. Update `sha`, `ref` and `date` in `abi.lock`.
2. Run `npm run generate` and check the counts printed per ontology.
3. Run `npm run build` and review new or renamed pages.
4. Commit the updated `generator/slugs.lock.json` in the same PR: it keeps the URL of renamed terms stable and redirects the old ones.

Details are in [`generator/README.md`](generator/README.md).

## Contributing

1. Branch from `main`, for example `feat/<issue>-<slug>` or `fix/<slug>`.
2. Edit hand-written pages in `site/docs/`. To change a term page, edit `content/overrides/` or the generator, never the generated files.
3. Before opening the PR, check that `npm ci && npm run build` passes from the root.
4. Open the PR against `main` with the [template](.github/pull_request_template.md). For UI changes, add screenshots in light, dark and mobile.

Commits follow [Conventional Commits](https://www.conventionalcommits.org/)
(`feat(site): …`, `fix(generator): …`). Conventions for contributors and agents
are in [AGENTS.md](AGENTS.md).

Questions and bugs: [GitHub issues](https://github.com/jupyter-naas/ontology/issues),
or the "Report an issue" link on every page.
