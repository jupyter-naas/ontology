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
import data from "@site/src/data/ontology/cco/information-content-entity.json";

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
| `term_page.enrich(builder, term, data)` | `generate()` › `emit`, before the JSON is written | Adds the template's extra fields (below) |
| `term_page.render_body(data)` | `render_page`, after the front matter | Returns the MDX body |

## Extra JSON fields (additive, `schema` stays 1)

```jsonc
{
  "siblings": [Ref],         // other children of the primary parent, by label, at most 24
  "siblings_total": 31,      // number of siblings before the cap
  "properties": [{           // classes: each property row also gets
    "definition": "…" | null,
    "domain": [Expr],
    "inverse_of": [Ref],
    "examples": ["…"]
  }]
}
```
