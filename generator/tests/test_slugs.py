"""Unit tests for generator/slugs.py (ADR 0001, D5).

Run: python -m unittest discover -s generator/tests
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import json  # noqa: E402
import tempfile  # noqa: E402

from slugs import (  # noqa: E402
    SlugTerm,
    assign_slugs,
    base_slug,
    pick_label,
    read_lock,
    short_hash,
    slugify,
    split_local_name,
    update_lock,
    write_lock,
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


def locked(terms: list[SlugTerm], lock: dict | None = None) -> tuple[dict[str, str], dict]:
    """One generator run: slugs with the lock, then the next lock."""
    lock = lock or {}
    slugs = assign_slugs(terms, lock=lock)
    return slugs, update_lock(lock, terms, slugs, {})


class TestSlugLock(unittest.TestCase):
    def test_empty_lock_gives_the_same_slugs(self) -> None:
        terms = [term("http://x/1", "Part"), term("http://x/2", "part", kind="property"), term("http://x/3", "Act")]
        self.assertEqual(assign_slugs(terms, lock={}), assign_slugs(terms))

    def test_lock_entries(self) -> None:
        _, lock = locked([term("http://x/1", "Information Content Entity")])
        self.assertEqual(
            lock,
            {
                "http://x/1": {
                    "ontology": "cco",
                    "slug": "information-content-entity",
                    "label": "Information Content Entity",
                    "parent": None,
                    "previous": [],
                }
            },
        )

    def test_new_term_never_takes_a_published_slug(self) -> None:
        _, lock = locked([term("http://x/1", "Act")])
        slugs, _ = locked([term("http://x/1", "Act"), term("http://x/0", "Act")], lock)
        self.assertEqual(slugs["http://x/1"], "act")
        self.assertEqual(slugs["http://x/0"], f"act-{short_hash('http://x/0')}")

    def test_kind_suffix_uses_the_locked_holder_kind(self) -> None:
        _, lock = locked([term("http://x/1", "Part")])
        slugs, _ = locked([term("http://x/1", "Part"), term("http://x/2", "part", kind="property")], lock)
        self.assertEqual(slugs, {"http://x/1": "part", "http://x/2": "part-property"})

    def test_collision_suffix_is_kept_when_the_other_term_disappears(self) -> None:
        slugs, lock = locked([term("http://x/1", "Act"), term("http://x/2", "Act")])
        slugs2, lock2 = locked([term("http://x/2", "Act")], lock)
        self.assertEqual(slugs2["http://x/2"], slugs["http://x/2"])
        self.assertTrue(lock2["http://x/1"]["removed"])
        self.assertEqual(lock2["http://x/1"]["slug"], slugs["http://x/1"])

    def test_label_change_moves_the_slug_and_records_the_old_path(self) -> None:
        _, lock = locked([term("http://x/1", "Old name")])
        slugs, lock = locked([term("http://x/1", "New name")], lock)
        self.assertEqual(slugs["http://x/1"], "new-name")
        self.assertEqual(lock["http://x/1"]["previous"], ["/cco/old-name"])
        # The old slug stays reserved for that term.
        slugs, _ = locked([term("http://x/1", "New name"), term("http://x/2", "Old name")], lock)
        self.assertEqual(slugs["http://x/2"], f"old-name-{short_hash('http://x/2')}")

    def test_label_change_back_reclaims_the_old_slug(self) -> None:
        _, lock = locked([term("http://x/1", "Old name")])
        _, lock = locked([term("http://x/1", "New name")], lock)
        slugs, lock = locked([term("http://x/1", "Old name")], lock)
        self.assertEqual(slugs["http://x/1"], "old-name")
        self.assertEqual(lock["http://x/1"]["previous"], ["/cco/new-name"])

    def test_case_only_label_change_keeps_the_slug(self) -> None:
        _, lock = locked([term("http://x/1", "information content entity")])
        slugs, lock = locked([term("http://x/1", "Information Content Entity")], lock)
        self.assertEqual(slugs["http://x/1"], "information-content-entity")
        self.assertEqual(lock["http://x/1"]["previous"], [])

    def test_ontology_move_records_the_old_path(self) -> None:
        _, lock = locked([term("http://x/1", "Brand", ontology="abi")])
        slugs, lock = locked([term("http://x/1", "Brand", ontology="applications")], lock)
        self.assertEqual(slugs["http://x/1"], "brand")
        self.assertEqual(lock["http://x/1"]["ontology"], "applications")
        self.assertEqual(lock["http://x/1"]["previous"], ["/abi/brand"])

    def test_removed_term_comes_back_with_its_slug(self) -> None:
        slugs, lock = locked([term("http://x/1", "Act"), term("http://x/2", "Act")])
        _, lock = locked([term("http://x/2", "Act")], lock)
        again, lock = locked([term("http://x/1", "Act"), term("http://x/2", "Act")], lock)
        self.assertEqual(again, slugs)
        self.assertNotIn("removed", lock["http://x/1"])

    def test_lock_is_order_independent(self) -> None:
        _, lock = locked([term("http://x/1", "Act")])
        terms = [term(f"http://x/{i}", "Act" if i % 2 else f"T{i}") for i in range(10)]
        self.assertEqual(assign_slugs(terms, lock=lock), assign_slugs(list(reversed(terms)), lock=lock))

    def test_read_write_round_trip(self) -> None:
        _, lock = locked([term("http://x/2", "B"), term("http://x/1", "A")])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "slugs.lock.json"
            self.assertEqual(read_lock(path), {})
            write_lock(path, lock)
            text = path.read_text(encoding="utf-8")
            self.assertEqual(json.loads(text), lock)
            self.assertEqual(read_lock(path), lock)
            self.assertLess(text.index("http://x/1"), text.index("http://x/2"))
            self.assertEqual(len(text.splitlines()), 4)  # one line per term


if __name__ == "__main__":
    unittest.main()
