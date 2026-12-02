# AGENTS.md

Guide for anyone (human or automated agent) contributing to this repository.
It is the source of truth for repo layout, local commands, branching and the
rules that keep parallel work on EPIC #1 conflict-free.

## Repo map

```
ontology/
├── AGENTS.md                    # this file
├── README.md                    # project overview + deployment
├── package.json                 # root wrapper: `npm run build` builds site/ into ./build (Cloudflare Pages)
├── package-lock.json            # root lockfile (no dependencies; needed by `npm ci`)
├── .nvmrc                       # Node version (20)
├── docker-compose.yaml          # optional containerised dev server
├── adr/                         # architecture decision records (0001 from #3)
├── .github/
│   ├── workflows/ci.yml         # PR build check (npm ci + npm run build)
│   └── pull_request_template.md
├── abi.lock                     # pinned jupyter-naas/abi tag + SHA used by the generator
├── generator/                   # Python generator: abi .ttl files -> MDX pages + JSON (see generator/README.md)
├── scripts/                     # build helpers (generate.sh runs the generator)
└── site/                        # Docusaurus 3 application
    ├── docusaurus.config.js     # aggregator only: imports site/config/* modules
    ├── config/                  # one module per concern (see table below)
    ├── sidebars.js
    ├── plugins/algolia-index/   # postBuild plugin pushing docs to Algolia
    ├── src/                     # React components, pages, custom CSS
    ├── static/                  # images and static assets
    └── docs/                    # Markdown content
        ├── ontology-essentials/ # hand-written framework docs
        ├── design-patterns/  guides/  reference/
        └── abi/  bfo/  cco/  applications/   # generated at build time, git-ignored (only index.md + _category_.json are tracked)
```

### `site/config/` modules

`site/docusaurus.config.js` only imports and assembles these modules. Put new
settings in the module of the matching concern, never directly in the
aggregator.

| Module | Content |
|---|---|
| `site/config/theme.js` | colorMode, prism, custom CSS, fonts, announcement bar |
| `site/config/navbar.js` | navbar |
| `site/config/footer.js` | footer |
| `site/config/seo.js` | metadata, image, headTags |
| `site/config/sitemap.js` | sitemap options |
| `site/config/routing.js` | trailingSlash, baseUrl |
| `site/config/build.js` | onBrokenLinks, onBrokenMarkdownLinks |
| `site/config/markdown.js` | markdown, themes |
| `site/config/search.js` | algolia (DocSearch) + algolia-index plugin |

## Running the site

Use Node 20 (`nvm use` reads `.nvmrc`).

```bash
# Development server with hot reload on http://localhost:3004
cd site && npm ci && npm start

# Production build, exactly as Cloudflare Pages and CI do it (from the repo root)
npm ci && npm run build      # output: ./build

# Serve the production build locally
cd site && npm run serve
```

`ALGOLIA_ADMIN_API_KEY` is **not** needed to build. Without it the
`algolia-index` plugin logs "Skipping Algolia indexing" and does nothing.
Do not set it locally unless you intend to overwrite the production search
index. Never commit it (`.env` files are git-ignored).

## Branching model

```
main
 └── epic/ontology-redesign-seo          # integration branch for EPIC #1 (PRs only)
      └── feat/<issue>-<slug>            # one branch + one worktree per sub-issue
```

- Create your branch from the epic branch:
  `git worktree add ../ontology-wt/<issue> -b feat/<issue>-<slug> origin/epic/ontology-redesign-seo`
- Work only in your worktree and on your branch. Never push to `main` or to
  `epic/ontology-redesign-seo`.
- Open the PR against `epic/ontology-redesign-seo`, never `main`.
- PR title: `[#<issue>] <issue title>`. PR body contains `Part of #1` and
  `Resolves #<issue>`.
- Commits follow Conventional Commits and reference the issue, e.g.
  `chore(config): split docusaurus config into modules (#2)`.

## Conflict rules

Several contributors work in parallel. These rules keep their changes from
colliding:

1. **Path ownership.** Every path has exactly one owner issue, listed under
   **Owns** in that issue's brief. To touch someone else's path, comment on
   its issue; the orchestrator decides.
2. **Exceptions:**
   - `package.json` files: each issue may only add or remove its own
     dependencies or scripts.
   - A few shared docs folders are split by section (diagram blocks, link
     fixes, prose, "related" blocks), as described in each brief.
3. **Lockfiles** (`package-lock.json`, `site/package-lock.json`): rebase on
   the epic branch, then re-run `npm install`. Never hand-merge them.
4. **Generated docs.** Since #4, generated docs
   (`site/docs/{abi,bfo,cco,applications}/**`, except each folder's `index.md`
   and `_category_.json`) and `site/src/data/ontology/**` are build output,
   git-ignored, and never committed. Run `npm run generate` to produce them
   locally.
5. **Config.** `site/docusaurus.config.js` is only an aggregator (since #2).
   Each concern lives in its own `site/config/*.js` module, owned by one
   issue.

## Pull requests

Use `.github/pull_request_template.md`. Every PR must include:

- `Part of #1` and `Resolves #<issue>`;
- the checks you ran, with their output (at least `npm ci && npm run build`
  from the repo root, plus the issue's Definition of done);
- any decision or deviation from the brief;
- **screenshots for UI changes**: dark, light and mobile.

CI (`.github/workflows/ci.yml`) runs `npm ci` + `npm run build` on every PR
to `main` or `epic/**`. It needs no secrets and must be green before merge.

## Deployment

Cloudflare Pages builds the repo root with `npm run build` and publishes
`build/`. Every branch gets a preview deployment. See the "Deployment"
section of `README.md`.
