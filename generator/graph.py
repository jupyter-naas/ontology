"""Hierarchy diagram data for the class pages (issue #9).

For every class, `class_graph` builds the data of the `<OntologyGraph>` React
component (`site/src/components/OntologyGraph`): the class, all its named
ancestors and its direct subclasses, with an edge from each parent to its
child. `generate.py` writes it to
`site/src/data/ontology/_graph/{ontology}/{slug}.json` (build output,
git-ignored) and `with_graph_block` adds the diagram to the class page.

Graph JSON (`schema` 1):

```jsonc
{
  "schema": 1,
  "direction": "TB",
  "focus": "<iri>",                      // the class of the page
  "nodes": [{
    "id": "<iri>", "label": "…",
    "ontology": "bfo" | "cco" | "abi" | "applications" | null,
    "url": "/{ontology}/{slug}" | null,   // null: the IRI has no page
    "description": "…" | null,           // definition, trimmed (tooltip)
    "role": "ancestor" | "focus" | "child" | "more"
  }],
  "edges": [{ "source": "<iri>", "target": "<iri>" }]   // parent -> child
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
MAX_CHILDREN = 12
TOOLTIP_MAX = 200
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

    def node(iri: Any, role: str) -> dict[str, Any]:
        ref = ref_of(iri)
        return {
            "id": ref["iri"],
            "label": ref["label"],
            "ontology": ref["ontology"],
            "url": ref["url"],
            "description": trim(definition(iri)),
            "role": role,
        }

    nodes = [node(iri, "ancestor") for iri in up]
    nodes.append(node(term.iri, "focus"))
    edges: list[dict[str, str]] = []
    in_graph = {str(i) for i in (term.iri, *up)}
    for iri in [*up, term.iri]:
        for parent in named_parents.get(iri, []):
            if str(parent) in in_graph:
                edges.append({"source": str(parent), "target": str(iri)})

    shown = children[:MAX_CHILDREN]
    for ref in shown:
        if ref["iri"] in in_graph:  # cycle through equivalent declarations
            continue
        nodes.append(node(ref["iri"], "child"))
        edges.append({"source": str(term.iri), "target": ref["iri"]})
    hidden = len(children) - len(shown)
    if hidden > 0:
        more_id = f"{term.iri}#more-subclasses"
        nodes.append(
            {
                "id": more_id,
                "label": f"+{hidden} more subclasses",
                "ontology": None,
                "url": "#subclasses",
                "description": f"See all {len(children)} subclasses below.",
                "role": "more",
            }
        )
        edges.append({"source": str(term.iri), "target": more_id})
    return {
        "schema": GRAPH_SCHEMA_VERSION,
        "direction": "TB",
        "focus": str(term.iri),
        "nodes": nodes,
        "edges": edges,
    }


def graph_path(data_dir: Path, ontology: str, slug: str) -> Path:
    return data_dir / GRAPH_DIR / ontology / f"{slug}.json"


def with_graph_block(page: str, ontology: str, slug: str, title: str) -> str:
    """Add the `<OntologyGraph>` import and a "Hierarchy" section to a class
    page rendered by `generate.render_page`: imports right after the front
    matter, the section right after the summary table (before the first `##`
    heading that follows it)."""
    imports = (
        f"{COMPONENT_IMPORT}\n"
        f"import hierarchy from '@site/src/data/ontology/{GRAPH_DIR}/{ontology}/{slug}.json';\n\n"
    )
    caption = f"Position of {title} in the class hierarchy: its ancestors and direct subclasses."
    section = (
        "## Hierarchy\n\n"
        f"<OntologyGraph data={{hierarchy}} title={{{_js_string(caption)}}} />\n\n"
    )
    end_front = page.index("\n---\n", 4) + len("\n---\n")
    page = page[:end_front] + "\n" + imports + page[end_front:].lstrip("\n")
    table = page.index("\n| IRI |")
    nxt = page.find("\n## ", table)
    if nxt == -1:
        return page.rstrip("\n") + "\n\n" + section
    return page[: nxt + 1] + section + page[nxt + 1 :]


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
    return with_graph_block(page, term.ontology.key, term.slug, title)
