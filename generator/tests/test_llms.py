"""Unit tests for generator/llms.py (#12).

Run: python -m unittest discover -s generator/tests
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import llms  # noqa: E402

LOCK = {"ref": "tag-1", "sha": "a" * 40, "date": "2026-11-24T14:34:31Z"}


def ref(label: str, ontology: str = "cco", slug: str | None = None) -> dict:
    slug = slug or label.lower().replace(" ", "-")
    return {"iri": f"https://example.org/{slug}", "label": label, "ontology": ontology, "url": f"/{ontology}/{slug}"}


def term(label: str, parent: dict | None = None, children: list | None = None) -> dict:
    r = ref(label)
    return {
        "iri": r["iri"], "id": "x", "kind": "class", "property_type": None, "ontology": "cco", "ontology_title": "CCO",
        "label": label, "slug": r["url"].split("/")[-1], "url": r["url"],
        "definition": f"A {label}.", "description": f"A {label}.", "alt_labels": [], "examples": [], "scope_notes": [],
        "comments": [], "definition_sources": [], "deprecated": False,
        "source": {"ref": "tag-1", "sha": LOCK["sha"], "path": "p.ttl", "url": "https://github.com/x/p.ttl"},
        "parents": [parent] if parent else [], "primary_parent": parent, "breadcrumb": [],
        "children": children or [], "equivalent_to": [], "restrictions": [], "disjoint_with": [],
        "properties": [], "range_of": [],
    }


class TermMarkdownTest(unittest.TestCase):
    def test_links_are_absolute_markdown_urls(self) -> None:
        data = term("Agent", children=[ref("Person")])
        text = llms.term_markdown(data, LOCK)
        self.assertIn("# Agent", text)
        self.assertIn("- Page: https://ontology.naas.ai/cco/agent", text)
        self.assertIn("- [Person](https://ontology.naas.ai/cco/person.md)", text)
        self.assertNotIn("](/", text)

    def test_restriction_expression(self) -> None:
        e = {"type": "some", "property": {"type": "ref", **ref("has part")}, "filler": {"type": "ref", **ref("Agent")}}
        self.assertEqual(
            llms.expr_text(e),
            "[has part](https://ontology.naas.ai/cco/has-part.md) some [Agent](https://ontology.naas.ai/cco/agent.md)",
        )

    def test_inherited_properties_are_listed_by_name_only(self) -> None:
        data = term("Agent")
        owner = ref("Entity", "bfo")
        data["properties"] = [
            {"property": ref("is about"), "property_type": "object", "range": [], "inherited_from": owner},
            {"property": ref("has name"), "property_type": "datatype", "range": [], "inherited_from": None},
        ]
        text = llms.term_markdown(data, LOCK)
        self.assertIn("- [has name](https://ontology.naas.ai/cco/has-name.md): datatype, range -", text)
        self.assertIn("- Inherited from [Entity](https://ontology.naas.ai/bfo/entity.md): [is about]", text)


class FinishTest(unittest.TestCase):
    def test_writes_llms_files_and_term_pages(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir, out_dir, docs_dir = root / "data", root / "static", root / "docs"
            (data_dir / "cco").mkdir(parents=True)
            docs_dir.mkdir()
            agent = term("Agent", children=[ref("Person")])
            person = term("Person", parent=ref("Agent"))
            terms = {}
            for t in (agent, person):
                terms[t["iri"]] = {k: t[k] for k in ("ontology", "slug", "url", "label", "kind")}
                (data_dir / "cco" / f"{t['slug']}.json").write_text(json.dumps(t), encoding="utf-8")
            (data_dir / "terms.json").write_text(json.dumps(terms), encoding="utf-8")
            (out_dir / "cco").mkdir(parents=True)
            (out_dir / "cco" / "stale.md").write_text("old", encoding="utf-8")

            counts = llms.finish(data_dir, LOCK, ["bfo", "cco"], out_dir=out_dir, docs_dir=docs_dir)

            self.assertEqual(counts, {"terms": 2})
            self.assertFalse((out_dir / "cco" / "stale.md").exists())
            self.assertTrue((out_dir / "cco" / "agent.md").exists())
            index = (out_dir / "llms.txt").read_text(encoding="utf-8")
            self.assertTrue(index.startswith("# Naas Ontology\n\n> "))
            self.assertIn("- [Agent](https://ontology.naas.ai/cco/agent.md)", index)
            self.assertIn("https://ontology.naas.ai/llms-full.txt", index)
            full = (out_dir / "llms-full.txt").read_text(encoding="utf-8")
            self.assertIn("# Agent", full)
            self.assertIn("# Person", full)


if __name__ == "__main__":
    unittest.main()
