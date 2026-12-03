# `<OntologyClass>`

Page body of every generated class and property page (`/{ontology}/{slug}`),
issue #8. It is fed by the generator's lean page view model
(`site/src/data/ontology/_pages/{ontology}/{slug}.json`, schema in
`generator/templates/README.md`), not by the full per-term JSON: the full
files are too big to bundle into 3,500 pages.

```mdx
import OntologyClass, {tocFor} from "@site/src/components/OntologyClass";
import data from "@site/src/data/ontology/_pages/cco/information-content-entity.json";

export const toc = tocFor(data);

export const ontologyTerm = data;

<OntologyClass data={data} />
```

The generator writes this MDX (`generator/templates/term_page.py`); don't
write it by hand.

## Layout

1. **Header**: breadcrumb (ontology › primary-parent chain › term, ADR D3),
   H1 = label, subtitle = definition, chips (ontology, kind, deprecated,
   aliases).
2. **Metadata card**: IRI as text with a "Copy IRI" button (IRIs are never
   links, ADR D7), parent class/property, inverse and characteristics
   (properties), module; actions "View on BFO/CCO" (BFO and CCO IRIs only),
   "Download .ttl" (`/ontologies/{module}.ttl`, served by #14) and "View
   source" (the `.ttl` file in jupyter-naas/abi).
3. **Hierarchy**: slot, see below.
4. **Properties** (classes): declared on this class; inherited, one collapsed
   group per ancestor (closest first, capped, with a link to the ancestor's
   page for the full list); "Used as the range of".
   **Domain and range** (properties).
5. **Logical axioms** (classes): equivalent classes, restrictions, disjoint
   classes.
6. **Notes**: scope notes, comments, definition sources.
7. **Examples**: textual examples from the ontology, then generated Turtle
   and SPARQL (`examples.js`).
8. **Related**: sibling classes/properties (capped, see the generator), and
   the docs.naas.ai slot.

Every section that has nothing to show is left out: no "Not defined.". The
section list lives in `sections.js` and feeds both the component and the
right-hand table of contents (`tocFor`), so they never disagree. Headings:
one H1, H2 per section, H3 inside sections.

Property tables (`PropertyTable.js`) are real tables (Property · Domain →
Range) with an expandable details row (definition, inverse, examples). At
≤ 768px they become one card per property.

## Slots

### Hierarchy (`renderHierarchy`, for #9)

```jsx
<OntologyClass
  data={data}
  renderHierarchy={({data, fallback}) => <OntologyGraph data={data} fallback={fallback} />}
/>
```

- Rendered inside `<section aria-labelledby="hierarchy">`, under the
  "Hierarchy" H2, in `<div data-slot="hierarchy">`.
- `data` is the page view model (`breadcrumb`, `parents`, `primary_parent`,
  `children` + `children_total` give ancestors and direct
  subclasses/subproperties, as `{label, url}` links). A graph that needs
  more (e.g. definitions on hover) should import its own lean data rather
  than the full per-term JSON, to keep the build within the default heap.
- `fallback` is the default content: `<HierarchyList data={data} />`, a static
  nested list (primary-parent chain › term › direct children, plus "Also a
  direct subclass of …" for other parents), rendered at build time with
  links. #9 can keep it as the static/`sr-only` equivalent of the diagram.
  `HierarchyList` is also exported from this module.
- Without `renderHierarchy`, `fallback` is rendered. The section is omitted
  when the term has no parents and no children.

To make the graph the default for every page, either pass `renderHierarchy`
in the generated MDX (`generator/templates/term_page.py`) or set it as the
default value of the prop in `index.js`; both are one-line changes.

### Related docs (`relatedDocs`, for #16)

```jsx
<OntologyClass data={data} relatedDocs={[{title, href, description?}]} />
```

Shown under "Related › On docs.naas.ai" (`<div data-slot="related-docs">`),
hidden when empty. Pass the same list to `tocFor(data, {relatedDocs})` so the
table of contents lists the heading.

## Theme integration

`site/src/theme/DocItem/` detects term pages through the `ontologyTerm`
export (`useOntologyTerm()` from `site/src/theme/DocItem/termContext.js`):
on those pages it renders neither the sidebar breadcrumb (`<DocBreadcrumbs>`)
nor the synthetic H1, which this component renders itself.
