"""Unit tests for generator/slugs.py (ADR 0001, D5).

Run: python -m unittest discover -s generator/tests
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from slugs import (  # noqa: E402
    SlugTerm,
    assign_slugs,
    base_slug,
    pick_label,
    short_hash,
    slugify,
    split_local_name,
)


class TestSlugify(unittest.TestCase):
    def test_adr_examples(self) -> None:
        examples = {
            "Information Content Entity": "information-content-entity",
            "generically dependent continuant": "generically-dependent-continuant",
            "has_part": "has-part",
            "ICE (CCO)": "ice-cco",
            "Café ownership": "cafe-ownership",
            "Person's role": "persons-role",
            "Person’s role": "persons-role",
        }
        for label, slug in examples.items():
            with self.subTest(label=label):
                self.assertEqual(slugify(label), slug)

    def test_non_ascii_is_dropped(self) -> None:
        self.assertEqual(slugify("日本 model"), "model")
        self.assertEqual(slugify("日本"), "")

    def test_long_labels_are_cut_at_a_word_boundary(self) -> None:
        label = " ".join(["word"] * 30)  # 149 characters
        slug = slugify(label)
        self.assertLessEqual(len(slug), 80)
        self.assertFalse(slug.endswith("-"))
        self.assertEqual(slug, "-".join(["word"] * 16))

    def test_long_single_word_is_hard_cut(self) -> None:
        self.assertEqual(slugify("a" * 100), "a" * 80)


class TestLabels(unittest.TestCase):
    def test_split_local_name(self) -> None:
        self.assertEqual(split_local_name("http://x/AIAgent"), "AI Agent")
        self.assertEqual(
            split_local_name("http://x#hasBackingDataSource"), "has Backing Data Source"
        )
        self.assertEqual(split_local_name("http://purl.obolibrary.org/obo/BFO_0000001"), "BFO 0000001")

    def test_label_priority(self) -> None:
        iri = "http://x/hasBackingDataSource"
        self.assertEqual(pick_label([("b", "en"), ("a", None)], [], iri), "b")
        self.assertEqual(pick_label([("a", None), ("z", "fr")], [], iri), "a")
        self.assertEqual(pick_label([("z", "fr")], [("pref", "en")], iri), "pref")
        self.assertEqual(pick_label([], [], iri), "has Backing Data Source")

    def test_smallest_candidate_wins(self) -> None:
        self.assertEqual(pick_label([("beta", "en"), ("alpha", "en")], [], "http://x/y"), "alpha")

    def test_base_slug_falls_back_to_local_name_then_hash(self) -> None:
        self.assertEqual(base_slug("", "http://x/hasBackingDataSource"), "has-backing-data-source")
        self.assertEqual(base_slug("日本", "http://x/日本"), f"term-{short_hash('http://x/日本')}")


def term(iri: str, label: str, kind: str = "class", ontology: str = "cco", module: str = "") -> SlugTerm:
    return SlugTerm(iri=iri, ontology=ontology, label=label, kind=kind, module=module)


class TestAssignSlugs(unittest.TestCase):
    def test_no_collision(self) -> None:
        result = assign_slugs([term("http://x/1", "Act"), term("http://x/2", "Agent")])
        self.assertEqual(result, {"http://x/1": "act", "http://x/2": "agent"})

    def test_different_ontologies_never_collide(self) -> None:
        result = assign_slugs([term("http://a/1", "Entity", ontology="bfo"), term("http://b/1", "Entity")])
        self.assertEqual(set(result.values()), {"entity"})

    def test_kind_suffix(self) -> None:
        result = assign_slugs([term("http://x/1", "Part"), term("http://x/2", "part", kind="property")])
        self.assertEqual(result, {"http://x/1": "part-class", "http://x/2": "part-property"})

    def test_module_suffix_only_in_applications(self) -> None:
        apps = [
            term("http://x/1", "Repository", ontology="applications", module="github"),
            term("http://x/2", "Repository", ontology="applications", module="gitlab"),
        ]
        self.assertEqual(
            assign_slugs(apps),
            {"http://x/1": "repository-github", "http://x/2": "repository-gitlab"},
        )
        same = [term("http://x/1", "Repository", module="github"), term("http://x/2", "Repository", module="gitlab")]
        self.assertEqual(
            assign_slugs(same),
            {"http://x/1": f"repository-{short_hash('http://x/1')}", "http://x/2": f"repository-{short_hash('http://x/2')}"},
        )

    def test_hash_suffix_when_kinds_are_equal(self) -> None:
        result = assign_slugs([term("http://x/1", "Act"), term("http://x/2", "ACT")])
        self.assertEqual(result["http://x/1"], f"act-{short_hash('http://x/1')}")
        self.assertEqual(result["http://x/2"], f"act-{short_hash('http://x/2')}")

    def test_reserved_index_slug(self) -> None:
        result = assign_slugs([term("http://x/1", "Index")])
        self.assertEqual(result["http://x/1"], f"index-{short_hash('http://x/1')}")

    def test_suffix_avoids_existing_slugs(self) -> None:
        result = assign_slugs(
            [
                term("http://x/1", "Part"),
                term("http://x/2", "Part", kind="property"),
                term("http://x/3", "Part class"),
            ]
        )
        self.assertEqual(result["http://x/3"], "part-class")
        self.assertEqual(result["http://x/1"], f"part-{short_hash('http://x/1')}")
        self.assertEqual(len(set(result.values())), 3)

    def test_order_independent(self) -> None:
        terms = [term(f"http://x/{i}", "Same" if i % 2 else f"T{i}") for i in range(20)]
        self.assertEqual(assign_slugs(terms), assign_slugs(list(reversed(terms))))


if __name__ == "__main__":
    unittest.main()
