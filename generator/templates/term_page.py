"""MDX template for class and property pages (issue #8).

Every term page is a thin MDX file that imports the term's JSON data and
renders it with the `<OntologyClass>` React component
(`site/src/components/OntologyClass`). The page layout lives in the
component, not in the generated Markdown, so changing the template never
needs a regeneration of the content, only of the component.

Two hooks are called by `generate.py`:

- `enrich(builder, term, data)` adds the fields the template needs to the
  per-term JSON, before it is written (additive, `schema` stays 1):
  `siblings`, `siblings_total`, and for each class property row
  `definition`, `domain`, `inverse_of`, `examples`;
- `render_body(data)` returns the MDX body (after the front matter).

See `generator/templates/README.md`.
"""

from __future__ import annotations

import json
from typing import Any

from rdflib import URIRef

COMPONENT = "@site/src/components/OntologyClass"
DATA_ROOT = "@site/src/data/ontology"
# Sibling lists are capped: some parents (e.g. "Act") have hundreds of
# children. The page says how many more there are and links to the parent.
SIBLINGS_MAX = 24
CACHE_ATTR = "_term_page_property_details"


def _property_details(builder: Any, iri: URIRef) -> dict[str, Any]:
    """Definition, domain, inverse and examples of a property, cached per run."""
    cache: dict[URIRef, dict[str, Any]] = getattr(builder, CACHE_ATTR, None) or {}
    setattr(builder, CACHE_ATTR, cache)
    if iri not in cache:
        term = builder.site.terms[iri]
        full = builder.data(term)
        cache[iri] = {
            "definition": full["definition"],
            "domain": full["domain"],
            "inverse_of": full["inverse_of"],
            "examples": full["examples"],
        }
    return cache[iri]


def enrich(builder: Any, term: Any, data: dict[str, Any]) -> None:
    """Add the fields used by the page template to `data` (in place)."""
    site = builder.site
    siblings: list[dict[str, Any]] = []
    parent = data.get("primary_parent")
    if parent is not None:
        parent_iri = URIRef(parent["iri"])
        pool = builder.sub_props[parent_iri] if term.kind == "property" else builder.named_children[parent_iri]
        siblings = site.sorted_refs(i for i in pool if i != term.iri)
    data["siblings"] = siblings[:SIBLINGS_MAX]
    data["siblings_total"] = len(siblings)
    if term.kind == "class":
        for row in data["properties"]:
            row.update(_property_details(builder, URIRef(row["property"]["iri"])))


def render_body(data: dict[str, Any]) -> list[str]:
    """MDX body: imports, the `toc` export and the component."""
    data_path = f"{DATA_ROOT}/{data['ontology']}/{data['slug']}.json"
    return [
        f"import OntologyClass, {{tocFor}} from {json.dumps(COMPONENT)};",
        f"import data from {json.dumps(data_path)};",
        "",
        # Own ESM block, one statement: Docusaurus then keeps this `toc`
        # (the right-hand table of contents) instead of collecting headings.
        "export const toc = tocFor(data);",
        "",
        # Lets the DocItem theme detect term pages and read their data.
        "export const ontologyTerm = data;",
        "",
        "<OntologyClass data={data} />",
        "",
    ]
