"""Hierarchy diagram data for the class pages (issue #9).

For every class, `class_graph` builds the data of the `<OntologyGraph>` React
component (`site/src/components/OntologyGraph`): the class, all its named
ancestors and its direct subclasses, with an edge from each parent to its
child. `generate.py` writes it to
`site/src/data/ontology/_graph/{ontology}/{slug}.json` (build output,
git-ignored) and `with_graph_block` adds the diagram to the class page.

Graph JSON (`schema` 1). Lean on purpose: every class page imports its own
file (about 1.7 KB on average, ~4 MB for all 2,400 classes), never the full term
JSON.

```jsonc
{
  "schema": 1,
  "focus": "n3",                         // id of the class of the page
  "nodes": [{
    "id": "n0",                          // short id, local to the file
    "label": "…",
    "ontology": "bfo" | "cco" | "abi" | "applications",  // omitted: no page
    "url": "/{ontology}/{slug}",         // omitted: the IRI has no page
    "description": "…",                  // definition, trimmed (tooltip); omitted if none
    "role": "focus" | "child" | "more"   // omitted: ancestor
  }],
  "edges": [["n0", "n1"]]                // [parent, child]
}
```

Nodes are sorted ancestors first (closest first), then the class, then its
subclasses by label, so the output is stable across runs. Classes with more
than `MAX_CHILDREN` subclasses show the first ones and a `more` node linking
to the page's "Subclasses" section, which lists them all.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

IAO_DEFINITION = "http://purl.obolibrary.org/obo/IAO_0000115"

GRAPH_SCHEMA_VERSION = 1
GRAPH_DIR = "_graph"
MAX_CHILDREN = 10
TOOLTIP_MAX = 120
COMPONENT_IMPORT = "import OntologyGraph from '@site/src/components/OntologyGraph';"


def trim(text: str | None, limit: int = TOOLTIP_MAX) -> str | None:
    if not text:
        return None
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:.")
    return cut + "…"


def class_graph(
    ref_of: Callable[[Any], dict[str, Any]],
    named_parents: dict[Any, list[Any]],
    ancestors: Callable[[Any], list[Any]],
    term: Any,
    children: list[dict[str, Any]],
    definition: Callable[[Any], str | None],
) -> dict[str, Any] | None:
    """Graph of `term`: its ancestors, itself and its direct subclasses.

    `ref_of` returns the `Ref` of an IRI (`Site.ref`), `children` are the
    sorted refs of the term data, `definition` returns the definition of an
    IRI. Returns None when the class has neither parents nor
    subclasses (nothing to draw).
    """
    up = ancestors(term.iri)
    if not up and not children:
        return None

    nodes: list[dict[str, Any]] = []
    ids: dict[str, str] = {}

    def add(iri: Any, role: str) -> str:
        ref = ref_of(iri)
        nid = f"n{len(nodes)}"
        ids[str(iri)] = nid
        node: dict[str, Any] = {"id": nid, "label": ref["label"]}
        if ref["ontology"]:
            node["ontology"] = ref["ontology"]
        if ref["url"]:
            node["url"] = ref["url"]
        description = trim(definition(iri))
        if description:
            node["description"] = description
        if role != "ancestor":
            node["role"] = role
        nodes.append(node)
        return nid

    for iri in up:
        add(iri, "ancestor")
    focus = add(term.iri, "focus")
    edges: list[list[str]] = []
    for iri in [*up, term.iri]:
        for parent in named_parents.get(iri, []):
            if str(parent) in ids:
                edges.append([ids[str(parent)], ids[str(iri)]])

    shown = children[:MAX_CHILDREN]
    for ref in shown:
        if ref["iri"] in ids:  # cycle through equivalent declarations
            continue
        edges.append([focus, add(ref["iri"], "child")])
    hidden = len(children) - len(shown)
    if hidden > 0:
        more = f"n{len(nodes)}"
        nodes.append(
            {
                "id": more,
                "label": f"+{hidden} more subclasses",
                "url": "#subclasses",
                "description": f"See all {len(children)} subclasses below.",
                "role": "more",
            }
        )
        edges.append([focus, more])
    return {"schema": GRAPH_SCHEMA_VERSION, "focus": focus, "nodes": nodes, "edges": edges}


def graph_path(data_dir: Path, ontology: str, slug: str) -> Path:
    return data_dir / GRAPH_DIR / ontology / f"{slug}.json"


def with_graph_block(page: str, ontology: str, slug: str, title: str, has_more: bool = False) -> str:
    """Plug the `<OntologyGraph>` diagram into the "Hierarchy" slot of the
    class template (#8): add the imports right after the front matter and
    pass a `renderHierarchy` render prop to `<OntologyClass>`.

    When the diagram hides subclasses behind a "+N more" node (`has_more`),
    the template's full static list is kept below the diagram, collapsed,
    under the `#subclasses` anchor that node links to."""
    imports = (
        f"{COMPONENT_IMPORT}\n"
        f"import hierarchy from '@site/src/data/ontology/{GRAPH_DIR}/{ontology}/{slug}.json';\n\n"
    )
    caption = f"Position of {title} in the class hierarchy: its ancestors and direct subclasses."
    graph = f"<OntologyGraph data={{hierarchy}} title={{{_js_string(caption)}}} />"
    if has_more:
        body = (
            f"<>{graph}<details id=\"subclasses\"><summary>All subclasses</summary>{{fallback}}</details></>"
        )
    else:
        body = graph
    tag = "<OntologyClass data={data} />"
    if tag not in page:
        raise ValueError("class page has no <OntologyClass data={data} /> element to wire the diagram into")
    page = page.replace(tag, f"<OntologyClass data={{data}} renderHierarchy={{({{fallback}}) => ({body})}} />", 1)
    end_front = page.index("\n---\n", 4) + len("\n---\n")
    return page[:end_front] + "\n" + imports + page[end_front:].lstrip("\n")


def _js_string(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)


def definition_of(site: Any, iri: Any) -> str | None:
    """Same rule as the term data: definition, else the first comment."""
    from rdflib import URIRef
    from rdflib.namespace import RDFS, SKOS

    iri = URIRef(str(iri))
    found = site.best_literal(site.terms.get(iri), iri, SKOS.definition, URIRef(IAO_DEFINITION))
    if found:
        return found
    comments = site.all_literals(iri, RDFS.comment)
    return comments[0] if comments else None


def add_class_graph(builder: Any, term: Any, data: dict[str, Any], data_dir: Path, page: str) -> str:
    """Hook called by `generate.py` for every class: writes the graph JSON and
    returns the page with its "Hierarchy" diagram (unchanged when there is
    nothing to draw)."""
    from rdflib import URIRef

    site = builder.site
    graph = class_graph(
        lambda iri: site.ref(URIRef(str(iri))),
        builder.named_parents,
        builder.ancestors,
        term,
        data["children"],
        lambda iri: definition_of(site, iri),
    )
    if graph is None:
        return page
    path = graph_path(data_dir, term.ontology.key, term.slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(graph, ensure_ascii=False, separators=(",", ":")) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    title = data["label"][:1].upper() + data["label"][1:]
    has_more = any(node.get("role") == "more" for node in graph["nodes"])
    return with_graph_block(page, term.ontology.key, term.slug, title, has_more)
