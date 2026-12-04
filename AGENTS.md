# AGENTS.md

Guide for anyone (human or automated agent) contributing to this repository:
repo layout, local commands, branching, and the rules that keep the generated
content, the config and parallel work consistent. The project overview and
deployment settings are in [README.md](README.md).

## Repo map

```
ontology/
├── AGENTS.md                    # this file
├── README.md                    # project overview, deployment, CI
├── package.json                 # root scripts: `npm run build` = generator tests + generate + site build -> ./build
├── package-lock.json            # root lockfile (no dependencies; needed by `npm ci`)
├── .nvmrc                       # Node version (20)
├── docker-compose.yaml          # optional containerised dev server (doesn't run the generator)
├── abi.lock                     # pinned jupyter-naas/abi tag + SHA used by the generator
├── adr/                         # architecture decision records (0001: architecture and URL scheme)
├── generator/                   # Python generator: abi .ttl -> MDX pages, JSON, redirects, llms.txt (see generator/README.md)
├── content/overrides/           # hand-written sections merged into generated term pages (see content/README.md)
├── scripts/                     # generate.sh, check-redirects.mjs (see scripts/README.md)
├── functions/                   # Cloudflare Pages Functions: IRI dereferencing and legacy redirects (ADR 0001 D6, D7)
├── lighthouserc.json            # Lighthouse CI pages and thresholds
├── lychee.toml                  # link checker settings
├── .github/
│   ├── workflows/               # ci, lighthouse (+ a11y), links, links-weekly (see README "Continuous integration")
│   └── pull_request_template.md
└── site/                        # Docusaurus 3 application
    ├── docusaurus.config.js     # aggregator only: imports site/config/* modules
    ├── config/                  # one module per concern (see table below)
    ├── sidebars.js
    ├── plugins/                 # algolia-index (postBuild index push), large-route-table, trim-docs-props
    ├── src/components/          # OntologyGraph (React Flow diagrams), OntologyClass, OntologyLayers, SevenBuckets, JsonLd, RelatedDocs
    ├── src/theme/               # swizzles: Navbar, Footer, DocItem, DocBreadcrumbs, AnnouncementBar
    ├── static/                  # _redirects, _routes.json, robots.txt, llms.txt, images
    └── docs/                    # Markdown content
        ├── ontology-essentials/ design-patterns/ guides/ reference/   # hand-written
        ├── _diagrams.md         # how to draw diagrams (read before adding one)
        └── abi/ bfo/ cco/ applications/   # generated at build time, git-ignored (only index.md + _category_.json are tracked)
```

### `site/config/` modules

`site/docusaurus.config.js` only imports and assembles these modules. Put new
settings in the module of the matching concern, never directly in the
aggregator.

| Module | Content |
|---|---|
| `site/config/theme.js` | colorMode (light by default), prism, custom CSS, fonts, announcement bar |
| `site/config/navbar.js` | navbar |
| `site/config/footer.js` | footer |
| `site/config/seo.js` | metadata, image, headTags |
| `site/config/sitemap.js` | sitemap options |
| `site/config/routing.js` | trailingSlash, baseUrl |
| `site/config/build.js` | onBrokenLinks, onBrokenMarkdownLinks (`throw`; `LINKS_SEVERITY=warn` for the link workflows) |
| `site/config/markdown.js` | markdown, themes |
| `site/config/search.js` | algolia (DocSearch) + algolia-index plugin |

## Running the site

Use Node 20 (`nvm use` reads `.nvmrc`). The generator also needs Python ≥ 3.9
with pip, and git.

```bash
# Generate the term pages, then dev server with hot reload on http://localhost:3004
npm ci && (cd site && npm ci) && npm start

# Production build, exactly as Cloudflare Pages and CI run it (from the repo root)
npm ci && npm run build      # output: ./build

# Serve the production build locally
npm run serve
```

`cd site && npm start` starts the dev server without generating: the
`/bfo`, `/cco`, `/abi` and `/applications` pages only exist after
`npm run generate`.

`ALGOLIA_ADMIN_API_KEY` is **not** needed to build. Without it the
`algolia-index` plugin logs "Skipping Algolia indexing" and does nothing.
Do not set it locally unless you intend to overwrite the production search
index. Never commit it (`.env` files are git-ignored).

## Branching model

```
main                                     # production (ontology.naas.ai)
 ├── feat/<issue>-<slug>, fix/<slug>, docs/<slug>   # one branch (and one worktree) per change
 └── epic/<slug>                         # optional integration branch for a multi-PR effort
      └── feat/<issue>-<slug>
```

- Branch from `main` and open the PR against `main`. Never push to `main`
  directly.
- For an effort split into several PRs, an `epic/<slug>` integration branch
  can collect them. CI runs on PRs to `epic/**` too. Branch from the epic,
  open the PRs against it, and merge the epic into `main` at the end.
- Commits and PR titles follow Conventional Commits and reference the issue,
  e.g. `feat(generator): add property pages (#42)`.
- Squash-merge feature PRs. Keep the squash subject as the PR title.

## Rules

1. **Generated docs.** Generated docs
   (`site/docs/{abi,bfo,cco,applications}/**`, except each folder's `index.md`
   and `_category_.json`) and `site/src/data/ontology/**` are build output,
   git-ignored, and never committed. To change a term page, change the
   generator or `content/overrides/`, then run `npm run generate`.
2. **URLs.** Term URLs come from the generator (`generator/slugs.py`) and are
   frozen in `generator/slugs.lock.json`. An abi bump that adds or renames
   terms commits the updated lockfile in the same PR (see README "Updating the
   ABI ontologies"). Never break a published URL: redirect it.
3. **Config.** `site/docusaurus.config.js` is only an aggregator. Each concern
   lives in its own `site/config/*.js` module.
4. **Diagrams.** Use `<OntologyGraph>` (or a component built on it, such as
   `SevenBuckets`), never Mermaid blocks or diagram images. See
   `site/docs/_diagrams.md`.
5. **Lockfiles** (`package-lock.json`, `site/package-lock.json`): rebase on
   the target branch, then re-run `npm install`. Never hand-merge them.
6. **Parallel work.** When several people or agents work at the same time,
   agree on who owns which paths before starting (for an epic, list them in
   each issue). To touch a path someone else owns, ask on their issue first.

## Pull requests

Use `.github/pull_request_template.md`. Every PR must include:

- the issue it resolves (`Resolves #<issue>`), and `Part of #<epic>` for an
  epic;
- the checks you ran, with their output (at least `npm ci && npm run build`
  from the repo root);
- any decision or deviation from the issue;
- **screenshots for UI changes**: dark, light and mobile.

CI must be green before merge: `Build site` (`ci.yml`), Lighthouse and axe
(`lighthouse.yml`), and internal links (`links.yml`) when the site changes.
Lighthouse mobile performance only warns, because runner speed varies too
much. Check it on the preview with PageSpeed Insights. Changes limited to
root-level `*.md` files, `adr/**`, `LICENSE` or the PR template don't run CI.

## Deployment

Cloudflare Pages builds the repo root with `npm run build` and publishes
`build/`. `main` goes to production; every other branch gets a preview
deployment. A push whose last commit message contains `[CF-Pages-Skip]`
(anywhere, body included) isn't built: use it for feature branches whose
preview you don't need, and keep it out of squash and merge messages, or the
merge won't be deployed. See the "Deployment" section of `README.md`.
