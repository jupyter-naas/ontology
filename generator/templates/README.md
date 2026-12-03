# Page templates

`term_page.py` is the template of every class and property page (#8). The
page layout itself is the React component
[`<OntologyClass>`](../../site/src/components/OntologyClass/README.md); the
template only writes a thin MDX file that imports the term's JSON and renders
the component:

```mdx
---
(front matter written by generate.py: title, description, slug, keywords, …)
---

import OntologyClass, {tocFor} from "@site/src/components/OntologyClass";
import data from "@site/src/data/ontology/_pages/cco/information-content-entity.json";

export const toc = tocFor(data);

export const ontologyTerm = data;

<OntologyClass data={data} />
```

- `export const toc` must stay a one-statement ESM block: Docusaurus then uses
  it as the table of contents instead of collecting Markdown headings (there
  are none).
- `export const ontologyTerm` lets `site/src/theme/DocItem` recognise term
  pages (no sidebar breadcrumb, no synthetic H1) and read their data.

## Hooks in `generate.py`

| Hook | Called from | Does |
|---|---|---|
| `term_page.write_page_data(builder, term, data, data_dir)` | `generate()` › `emit`, after the full JSON is built | Writes the view model to `site/src/data/ontology/_pages/{ontology}/{slug}.json` |
| `term_page.render_body(data)` | `render_page`, after the front matter | Returns the MDX body |

The full per-term JSON (`site/src/data/ontology/{ontology}/{slug}.json`,
`generator/README.md`) is unchanged; #9 and other consumers keep using it.

## Why a view model

Every page imports its data into both the client and the server webpack
bundle. Importing the full JSON (≈ 97 MB over 3,565 pages, mostly repeated
inherited properties with full definitions and long child lists) made the
build run out of the default Node heap. The view model keeps only what the
page renders, with short references and capped lists: ≈ 13 MB in total.

## View model (`page_schema` 1)

```jsonc
{
  "page_schema": 1,
  "iri", "id", "kind", "property_type", "ontology", "ontology_title", "module",
  "label", "url", "definition", "alt_labels", "examples", "scope_notes",
  "comments", "definition_sources", "deprecated",
  "source_url": "https://github.com/jupyter-naas/abi/blob/<sha>/<path>",
  "parents": [Link], "primary_parent": Link | null, "breadcrumb": [Link],
  "children": [Link],          // first 50 by label
  "children_total": 168,
  "siblings": [Link],          // other children of the primary parent, first 12
  "siblings_total": 31,

  // classes
  "properties": [{             // declared on the class itself
    "property": Link+iri, "property_type", "range": [Expr+iri], "domain": [Expr],
    "definition": "≤ 160 chars" | null, "inverse_of": [Link], "examples": ["≤ 160 chars"]
  }],
  "inherited": [{              // one group per ancestor, closest first
    "owner": Link,
    "rows": [{ "label", "url", "range": "plain-text labels" }],   // first 8
    "total": 15
  }],
  "range_of": [Link], "range_of_total": 3,   // first 50
  "equivalent_to": [Expr], "restrictions": [Expr], "disjoint_with": [Link],

  // properties
  "domain": [Expr+iri], "range": [Expr+iri], "inverse_of": [Link], "characteristics": ["transitive"]
}
```

- `Link` = `{ "label", "url" }`, plus `"iri"` when `url` is null (shown as a
  tooltip; IRIs are never links, ADR D7). `Link+iri` / `Expr+iri` always carry
  `iri`: the Turtle and SPARQL examples need it.
- `Expr` is the generator's expression form (`generator/README.md`) with its
  references reduced to `Link`.
- The caps are constants at the top of `term_page.py`. Capped lists say how
  many more there are; the full lists are on the related pages (inherited
  properties on the ancestor's page, children in the sidebar tree).
