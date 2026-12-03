"""MDX template for class and property pages (issue #8).

Every term page is a thin MDX file that imports a *page view model* and
renders it with the `<OntologyClass>` React component
(`site/src/components/OntologyClass`). The layout lives in the component.

The view model is not the full per-term JSON (`{ontology}/{slug}.json`,
schema in `generator/README.md`, used by #9): it holds only what the page
renders, with short references and capped lists. Every page bundles its
view model in both the client and the server build, so its size is what
keeps the build within Node's default heap.

Hooks called by `generate.py`:

- `write_page_data(builder, term, data, data_dir)` writes the view model to
  `{data_dir}/_pages/{ontology}/{slug}.json`;
- `render_body(data)` returns the MDX body (after the front matter).

See `generator/templates/README.md` for the view model schema.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from rdflib import URIRef

PAGE_SCHEMA_VERSION = 1
COMPONENT = "@site/src/components/OntologyClass"
DATA_ROOT = "@site/src/data/ontology"
PAGES_DIR = "_pages"
# Caps on lists of links. Some parents have hundreds of children; the page
# says how many more there are (the sidebar tree lists them all).
CHILDREN_MAX = 50
SIBLINGS_MAX = 12
RANGE_OF_MAX = 50
# Inherited properties are listed in full on the ancestor's own page.
INHERITED_GROUP_MAX = 8
SHORT_DEFINITION_MAX = 160
CACHE_ATTR = "_term_page_property_details"


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------


def short_text(text: str | None, limit: int = SHORT_DEFINITION_MAX) -> str | None:
    if not text:
        return None
    if len(text) <= limit:
        return text
    cut = text.rfind(" ", 0, limit)
    cut = cut if cut > limit // 2 else limit - 1
    return text[:cut].rstrip(" ,;:.-") + "…"


def link(ref: dict[str, Any] | None, with_iri: bool = False) -> dict[str, Any] | None:
    """`{label, url}`, plus `iri` when there is no page (shown as a tooltip)
    or when asked for (the Turtle/SPARQL examples need it)."""
    if ref is None:
        return None
    out: dict[str, Any] = {"label": ref["label"], "url": ref["url"]}
    if with_iri or not ref["url"]:
        out["iri"] = ref["iri"]
    return out


def links(refs: list[dict[str, Any]], limit: int | None = None) -> list[dict[str, Any]]:
    chosen = refs if limit is None else refs[:limit]
    return [link(r) for r in chosen]


def expr(e: dict[str, Any], with_iri: bool = False) -> dict[str, Any]:
    """An `Expr` with its references reduced to `link()` form."""
    if e["type"] == "ref":
        return {"type": "ref", **link(e, with_iri)}
    out: dict[str, Any] = {}
    for key, value in e.items():
        if isinstance(value, dict) and "type" in value:
            out[key] = expr(value, with_iri)
        elif isinstance(value, list) and value and isinstance(value[0], dict) and "type" in value[0]:
            out[key] = [expr(v, with_iri) for v in value]
        else:
            out[key] = value
    return out


def exprs(values: list[dict[str, Any]], with_iri: bool = False) -> list[dict[str, Any]]:
    return [expr(v, with_iri) for v in values]


def expr_text(e: dict[str, Any]) -> str:
    """Plain-text form of an `Expr` (labels only, no links)."""
    kind = e["type"]
    if kind == "ref":
        return e["label"]
    if kind == "literal":
        return e["value"]
    if kind in ("or", "and"):
        return f" {kind} ".join(expr_text(o) for o in e["operands"])
    if kind == "not":
        return f"not {expr_text(e['operand'])}"
    if kind in ("some", "only", "value"):
        return f"{expr_text(e['property'])} {kind} {expr_text(e['filler'])}"
    if kind == "one_of":
        return "one of (" + ", ".join(expr_text(m) for m in e["members"]) + ")"
    if kind == "datatype_restriction":
        return expr_text(e["datatype"])
    return "…"


def _property_details(builder: Any, iri: URIRef) -> dict[str, Any]:
    """Domain, short definition, inverse and examples of a property, cached per run."""
    cache: dict[URIRef, dict[str, Any]] | None = getattr(builder, CACHE_ATTR, None)
    if cache is None:
        cache = {}
        setattr(builder, CACHE_ATTR, cache)
    if iri not in cache:
        full = builder.data(builder.site.terms[iri])
        cache[iri] = {
            "domain": exprs(full["domain"]),
            "definition": short_text(full["definition"]),
            "inverse_of": links(full["inverse_of"]),
            "examples": [short_text(e) for e in full["examples"][:2]],
        }
    return cache[iri]


# --------------------------------------------------------------------------
# View model
# --------------------------------------------------------------------------


def page_model(builder: Any, term: Any, data: dict[str, Any]) -> dict[str, Any]:
    """Everything `<OntologyClass>` renders, and nothing else."""
    site = builder.site
    siblings: list[dict[str, Any]] = []
    if data["primary_parent"] is not None:
        parent_iri = URIRef(data["primary_parent"]["iri"])
        pool = builder.sub_props[parent_iri] if term.kind == "property" else builder.named_children[parent_iri]
        siblings = site.sorted_refs(i for i in pool if i != term.iri)

    model: dict[str, Any] = {
        "page_schema": PAGE_SCHEMA_VERSION,
        "iri": data["iri"],
        "id": data["id"],
        "kind": data["kind"],
        "property_type": data["property_type"],
        "ontology": data["ontology"],
        "ontology_title": data["ontology_title"],
        "module": data["module"],
        "label": data["label"],
        "url": data["url"],
        "definition": data["definition"],
        "alt_labels": data["alt_labels"],
        "examples": data["examples"],
        "scope_notes": data["scope_notes"],
        "comments": data["comments"],
        "definition_sources": data["definition_sources"],
        "deprecated": data["deprecated"],
        "source_url": data["source"]["url"],
        "parents": links(data["parents"]),
        "primary_parent": link(data["primary_parent"]),
        "breadcrumb": links(data["breadcrumb"]),
        "children": links(data["children"], CHILDREN_MAX),
        "children_total": len(data["children"]),
        "siblings": links(siblings, SIBLINGS_MAX),
        "siblings_total": len(siblings),
    }

    if term.kind == "class":
        declared = []
        inherited: dict[str, dict[str, Any]] = {}
        for row in data["properties"]:
            prop = link(row["property"])
            if row["inherited_from"] is None:
                details = _property_details(builder, URIRef(row["property"]["iri"]))
                declared.append(
                    {
                        "property": link(row["property"], with_iri=True),
                        "property_type": row["property_type"],
                        "range": exprs(row["range"], with_iri=True),
                        **details,
                    }
                )
                continue
            owner = row["inherited_from"]
            group = inherited.setdefault(owner["iri"], {"owner": link(owner), "rows": []})
            # Inherited rows stay small: they repeat on every descendant page.
            group["rows"].append({**prop, "range": ", ".join(expr_text(e) for e in row["range"])})
        # Closest ancestor first (breadth-first order), then by label.
        rank = {str(iri): i for i, iri in enumerate(builder.ancestors(term.iri))}
        groups = sorted(
            inherited.items(), key=lambda kv: (rank.get(kv[0], len(rank)), kv[1]["owner"]["label"].casefold())
        )
        for _, group in groups:
            group["total"] = len(group["rows"])
            group["rows"] = group["rows"][:INHERITED_GROUP_MAX]
        model.update(
            {
                "properties": declared,
                "inherited": [g for _, g in groups],
                "range_of": links(data["range_of"], RANGE_OF_MAX),
                "range_of_total": len(data["range_of"]),
                "equivalent_to": exprs(data["equivalent_to"]),
                "restrictions": exprs(data["restrictions"]),
                "disjoint_with": links(data["disjoint_with"]),
            }
        )
    else:
        model.update(
            {
                "domain": exprs(data["domain"], with_iri=True),
                "range": exprs(data["range"], with_iri=True),
                "inverse_of": links(data["inverse_of"]),
                "characteristics": data["characteristics"],
            }
        )
    return model


def write_page_data(builder: Any, term: Any, data: dict[str, Any], data_dir: Path) -> None:
    path = data_dir / PAGES_DIR / data["ontology"] / f"{data['slug']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(page_model(builder, term, data), ensure_ascii=False, separators=(",", ":"))
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def render_body(data: dict[str, Any]) -> list[str]:
    """MDX body: imports, the `toc` export and the component."""
    data_path = f"{DATA_ROOT}/{PAGES_DIR}/{data['ontology']}/{data['slug']}.json"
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
