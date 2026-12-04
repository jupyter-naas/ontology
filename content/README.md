# content/

Hand-written content that the generator (`generator/`) merges into the
generated term pages. Everything else on a term page comes from the abi `.ttl`
files at the revision pinned in `abi.lock`.

The generator step that uses this folder is `generator/enrich.py`, hooked into
`generator/generate.py`. It also adds the "Used in ABI" section and decides
which pages search engines index (`generator/indexing_rules.py`). Tests:
`generator/tests/test_enrich.py`.

## Overrides: `content/overrides/{ontology}/{slug}.mdx`

One file per term, named after the page URL: `/cco/person` is
`content/overrides/cco/person.mdx`. The body is appended to the page under an
H2 "Modeling guide", after the generated sections, and its H3 headings are
added to the table of contents.

```mdx
---
iri: https://www.commoncoreontologies.org/ont00001262
---

One or two paragraphs: what the term is, how ABI uses it, links to related
terms ([Organization](/cco/organization)).

### When to use it

- ...

### Turtle example

```turtle
@prefix cco: <https://www.commoncoreontologies.org/> .
@prefix ex: <https://example.org/> .
ex:alice a cco:ont00001262 .
```

### SPARQL example

```sparql
PREFIX cco: <https://www.commoncoreontologies.org/>
SELECT ?person WHERE { ?person a cco:ont00001262 }
```
```

Rules, checked by the generator (the build fails on any of them):

- `iri:` in the front matter must be the IRI of the page's term. If a term's
  slug changes, the file has to be renamed: an override that matches no page
  fails the build.
- Only `###` headings (the page provides the H1 and the H2), and no two with
  the same text.
- Every `turtle` block parses (rdflib), and every `sparql` block's IRIs are
  read from its `PREFIX` declarations.
- Every BFO, CCO and `http://ontology.naas.ai/` IRI used in a code block is a
  term of the site. Example individuals go in `https://example.org/` (`ex:`).
- Every link to a term page (`/bfo/...`, `/cco/...`, `/abi/...`,
  `/applications/...`) points to an existing page.

Write only what the abi files or the upstream BFO/CCO definitions support.
Examples use the properties the term's page lists (domain, range, axioms) and,
when they exist, mirror the abi demo data and SPARQL queries.

The body is MDX: escape `{`, `}` and `<` in prose (`&#123;`, `&lt;`), or put
them in backticks.

## "Used in ABI"

For every term, the generator scans the abi `.ttl` files and records the files
that use the term, apart from the files that describe it (label, definition).
It leaves out the BFO and CCO modules, `naas_abi/ontologies/imports/**`
(copies of BFO/CCO), `NaasAbiOntology.ttl` (a consolidation of the
`processes/*.ttl` files, which are counted instead) and `naas-abi-cli/**`
(templates). Each file is listed once, by category:

| Category | Files | What is reported |
|---|---|---|
| In ontology modules | other `.ttl` files | subclasses, subproperties, axioms (restrictions, equivalent classes), domain and range |
| In processes | `**/processes/**` | same as modules |
| In SPARQL queries | `**/queries/**`, `*SparqlQueries.ttl` | the name of each query that mentions the term |
| In example data | `**/graphs/**`, `*-instances.ttl` | individuals typed with the term, statements using it as a property |

At most 8 files per category and 5 names per relation are shown, with a link to
the file on GitHub at the pinned revision.

A class that no file references directly, but whose subclasses are used, gets
the variant "ABI uses it through these subclasses", listing the closest used
subclass on each branch.

## Indexing rule

Each term page is either indexed (no robots tag, with the self-referencing
canonical URL from `generator/meta.py`) or marked
`<meta name="robots" content="noindex, follow">`. A noindex page stays on the
site and in the sidebar, and search engines still follow its links, but it is
not listed in search results and Docusaurus' sitemap plugin leaves it out of
`sitemap.xml`. First match wins:

| # | Condition | Decision | Reason code |
|---|---|---|---|
| 1 | The term has an override in `content/overrides/` | index | `curated` |
| 2 | BFO or CCO term used by at least one abi file (as above) | index | `used-in-abi` |
| 3 | BFO or CCO term not used by abi | noindex | `upstream-only` |
| 4 | ABI or Applications term, deprecated and not used by another abi file | noindex | `deprecated` |
| 5 | ABI or Applications term, no definition and not used by another abi file | noindex | `undefined` |
| 6 | Any other ABI or Applications term | index | `abi-term` |

Rationale: a BFO or CCO page that abi does not use only repeats the official
BFO/CCO documentation (duplicate, thin content). An ABI term with neither a
definition nor any use is a label and a table. Adding a definition in abi, an
override here, or a use in abi indexes the page again on the next build.

The generator writes the counts to `site/src/data/ontology/_enrich/report.json`
(not loaded by the site) and prints them:

```
enrich: 1798 indexed, 1760 noindex, 'Used in ABI' 578 direct + 23 through subclasses, 52 overrides
```

## Measuring thin content

```bash
python3 generator/indexing_rules.py measure build        # threshold: 150 words
python3 generator/indexing_rules.py measure build 300
```

It reads the `<article>` of every built term page and reports, for all,
indexed and noindex pages: the median word count, the pages under the
threshold, the pages that still say "Not defined", and the pages without a
canonical URL.
