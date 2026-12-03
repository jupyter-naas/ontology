"""Unit tests for generator/related_docs.py and the docs.naas.ai link mapping (issue #16).

Run: python -m unittest discover -s generator/tests
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import related_docs  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "site" / "docs"
SLUGS_LOCK = REPO / "generator" / "slugs.lock.json"
# Hand-written pages that must end with a "Learn more on docs.naas.ai" block.
LINKED_DIRS = ("ontology-essentials", "design-patterns")
HUBS = ("abi", "bfo", "cco", "applications")

MAPPING = {
    "docs": {
        "a": {"title": "A", "href": "https://docs.naas.ai/a", "description": "About A"},
        "b": {"title": "B", "href": "https://docs.naas.ai/b"},
    },
    "pages": {},
    "terms": {"ex:X": ["b", "a"]},
}

PAGE = """---
title: "X"
---

import OntologyClass, {tocFor} from "@site/src/components/OntologyClass";
import data from "@site/src/data/ontology/_pages/cco/x.json";

export const toc = tocFor(data);

export const ontologyTerm = data;

<OntologyClass data={data} renderHierarchy={({fallback}) => (fallback)} />
"""


def permalink(path: Path) -> str:
    """Docs permalink of a hand-written page (routeBasePath `/`, no trailing slash)."""
    text = path.read_text(encoding="utf-8")
    match = re.search(r"^slug:\s*(\S+)\s*$", text.split("\n---", 1)[0], re.M)
    if match:
        return match.group(1).strip("\"'")
    rel = path.relative_to(DOCS).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "index":
        parts.pop()
    return "/" + "/".join(parts)


class TestWire(unittest.TestCase):
    def test_term_with_links_gets_export_toc_and_prop(self) -> None:
        out = related_docs.wire(PAGE, "ex:X", MAPPING)
        export = re.search(r"^export const relatedDocs = (.*);$", out, re.M)
        assert export is not None
        self.assertEqual([d["title"] for d in json.loads(export.group(1))], ["B", "A"])
        self.assertIn("export const toc = tocFor(data, {relatedDocs});", out)
        self.assertNotIn("export const toc = tocFor(data);", out)
        self.assertIn("<OntologyClass data={data} relatedDocs={relatedDocs} renderHierarchy=", out)
        # One-statement ESM blocks: the export sits in its own block, before `toc`.
        self.assertLess(out.index("export const relatedDocs"), out.index("export const toc"))
        self.assertIn(";\n\nexport const toc", out)

    def test_page_with_enriched_toc_is_wired(self) -> None:
        # #15's enrich hook runs first and turns the toc into an array spread.
        enriched = PAGE.replace(
            "export const toc = tocFor(data);",
            'export const toc = [...tocFor(data), {"value": "Used in ABI", "id": "used-in-abi", "level": 2}];',
        )
        out = related_docs.wire(enriched, "ex:X", MAPPING)
        self.assertIn('export const toc = [...tocFor(data, {relatedDocs}), {"value": "Used in ABI"', out)
        self.assertIn("<OntologyClass data={data} relatedDocs={relatedDocs}", out)
        self.assertLess(out.index("export const relatedDocs"), out.index("export const toc"))
        self.assertIn(";\n\nexport const toc", out)

    def test_term_without_links_is_unchanged(self) -> None:
        self.assertEqual(related_docs.wire(PAGE, "ex:Y", MAPPING), PAGE)

    def test_page_without_template_fails_loudly(self) -> None:
        with self.assertRaises(ValueError):
            related_docs.wire("---\ntitle: x\n---\n\n# X\n", "ex:X", MAPPING)


class TestMapping(unittest.TestCase):
    mapping = related_docs.load()

    def test_docs_are_docs_naas_ai_pages(self) -> None:
        for doc_id, doc in self.mapping["docs"].items():
            with self.subTest(doc_id):
                self.assertRegex(doc["href"], r"^https://docs\.naas\.ai/[a-z0-9_/-]+(#[a-z0-9-]+)?$")
                self.assertTrue(doc["title"].strip())

    def test_every_reference_exists_and_every_doc_is_used(self) -> None:
        used: set[str] = set()
        for section in ("pages", "terms"):
            for key, ids in self.mapping[section].items():
                with self.subTest(section=section, key=key):
                    self.assertTrue(ids)
                    self.assertEqual(len(ids), len(set(ids)))
                    self.assertLessEqual(set(ids), set(self.mapping["docs"]))
                used.update(ids)
        self.assertEqual(used, set(self.mapping["docs"]))

    def test_terms_have_pages(self) -> None:
        lock = json.loads(SLUGS_LOCK.read_text(encoding="utf-8"))
        for iri in self.mapping["terms"]:
            with self.subTest(iri):
                self.assertIn(iri, lock)
                self.assertFalse(lock[iri].get("removed"))

    def test_hub_and_editorial_pages_link_to_docs_naas_ai(self) -> None:
        pages = [p for d in LINKED_DIRS for p in sorted((DOCS / d).glob("*.md*"))]
        pages += [DOCS / hub / "index.md" for hub in HUBS]
        for path in pages:
            with self.subTest(str(path.relative_to(DOCS))):
                text = path.read_text(encoding="utf-8")
                self.assertIn("<RelatedDocs />", text)
                self.assertIn(permalink(path), self.mapping["pages"])

    def test_pages_using_the_component_are_mapped(self) -> None:
        for path in sorted(DOCS.rglob("*.md*")):
            if "<RelatedDocs />" in path.read_text(encoding="utf-8"):
                with self.subTest(str(path.relative_to(DOCS))):
                    self.assertIn(permalink(path), self.mapping["pages"])


if __name__ == "__main__":
    unittest.main()
