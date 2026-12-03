"""Unit tests for generator/graph.py (issue #9, class hierarchy diagrams).

Run: python -m unittest discover -s generator/tests
"""

from __future__ import annotations

import sys
import unittest
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from graph import MAX_CHILDREN, class_graph, trim, with_graph_block  # noqa: E402

PARENTS = {
    "ex:B": ["ex:A"],
    "ex:C": ["ex:B", "ex:X"],
    "ex:X": ["ex:A"],
}


def ancestors(iri: str) -> list[str]:
    order: list[str] = []
    frontier = [iri]
    while frontier:
        nxt = []
        for node in frontier:
            for parent in PARENTS.get(node, []):
                if parent not in order:
                    order.append(parent)
                    nxt.append(parent)
        frontier = sorted(nxt)
    return order


def ref_of(iri: str) -> dict:
    name = iri.split(":")[1]
    return {"iri": iri, "label": f"label {name}", "ontology": "cco", "url": f"/cco/{name.lower()}"}


@dataclass
class FakeTerm:
    iri: str


def children(n: int) -> list[dict]:
    return [ref_of(f"ex:K{i:02d}") for i in range(n)]


class TestClassGraph(unittest.TestCase):
    def graph(self, iri: str, kids: list[dict]):
        return class_graph(ref_of, PARENTS, ancestors, FakeTerm(iri), kids, lambda i: f"def of {i}")

    def test_ancestors_focus_and_children(self) -> None:
        g = self.graph("ex:C", children(2))
        label = {n["id"]: n["label"] for n in g["nodes"]}
        roles = [(n["label"], n.get("role", "ancestor")) for n in g["nodes"]]
        self.assertEqual(
            roles,
            [("label B", "ancestor"), ("label X", "ancestor"), ("label A", "ancestor"), ("label C", "focus"),
             ("label K00", "child"), ("label K01", "child")],
        )
        edges = {(label[s], label[t]) for s, t in g["edges"]}
        self.assertEqual(
            edges,
            {("label A", "label B"), ("label A", "label X"), ("label B", "label C"), ("label X", "label C"),
             ("label C", "label K00"), ("label C", "label K01")},
        )
        self.assertEqual(label[g["focus"]], "label C")
        self.assertEqual(g["nodes"][0], {"id": "n0", "label": "label B", "ontology": "cco", "url": "/cco/b",
                                         "description": "def of ex:B"})

    def test_nothing_to_draw(self) -> None:
        self.assertIsNone(self.graph("ex:A", []))

    def test_many_children_get_a_more_node(self) -> None:
        g = self.graph("ex:A", children(MAX_CHILDREN + 5))
        kids = [n for n in g["nodes"] if n.get("role") == "child"]
        more = [n for n in g["nodes"] if n.get("role") == "more"]
        self.assertEqual(len(kids), MAX_CHILDREN)
        self.assertEqual(len(more), 1)
        self.assertEqual(more[0]["label"], "+5 more subclasses")
        self.assertEqual(more[0]["url"], "#subclasses")


class TestTrim(unittest.TestCase):
    def test_trim(self) -> None:
        self.assertIsNone(trim(None))
        self.assertEqual(trim("a  b\n c"), "a b c")
        long = "word " * 100
        out = trim(long, 50)
        self.assertLessEqual(len(out), 50)
        self.assertTrue(out.endswith("…"))


PAGE = """---
title: "X"
slug: "/cco/x"
---

import OntologyClass, {tocFor} from "@site/src/components/OntologyClass";
import data from "@site/src/data/ontology/_pages/cco/x.json";

export const toc = tocFor(data);

export const ontologyTerm = data;

<OntologyClass data={data} />
"""


class TestGraphBlock(unittest.TestCase):
    def test_imports_after_front_matter_and_graph_in_hierarchy_slot(self) -> None:
        out = with_graph_block(PAGE, "cco", "x", "X")
        self.assertIn("---\n\nimport OntologyGraph from '@site/src/components/OntologyGraph';\n", out)
        self.assertIn("import hierarchy from '@site/src/data/ontology/_graph/cco/x.json';", out)
        self.assertIn("<OntologyClass data={data} renderHierarchy={({fallback}) => (<OntologyGraph data={hierarchy} title={", out)
        self.assertNotIn("<OntologyClass data={data} />", out)
        self.assertNotIn("## Hierarchy", out)
        self.assertNotIn("id=\"subclasses\"", out)
        # The template's own imports and exports are kept.
        self.assertEqual(out.count("export const toc = tocFor(data);"), 1)

    def test_more_node_keeps_the_full_list_under_subclasses_anchor(self) -> None:
        out = with_graph_block(PAGE, "cco", "x", "X", has_more=True)
        self.assertIn('<details id="subclasses"><summary>All subclasses</summary>{fallback}</details>', out)

    def test_page_without_template_element_fails_loudly(self) -> None:
        with self.assertRaises(ValueError):
            with_graph_block("---\ntitle: x\n---\n\n# X\n", "cco", "x", "X")


if __name__ == "__main__":
    unittest.main()
