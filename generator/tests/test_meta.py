"""Unit tests for generator/meta.py (issue #10, ADR 0001 D2 and D4).

Run: python -m unittest discover -s generator/tests
"""

from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from meta import (  # noqa: E402
    DESCRIPTION_MAX,
    TermRecord,
    assign_meta,
    base_description,
    canonical_url,
    head_mdx,
    keywords,
    uniqueness_stats,
)

ICE = TermRecord(
    iri="https://www.commoncoreontologies.org/ont00000958",
    id="ont00000958",
    url="/cco/information-content-entity",
    kind="class",
    property_type=None,
    label="Information Content Entity",
    ontology_title="CCO",
    ontology_name="Common Core Ontologies",
    module="InformationEntityOntology",
    definition=(
        "A Generically Dependent Continuant that generically depends on some Information Bearing Entity "
        "and stands in relation of aboutness to some Entity."
    ),
    parent_label="Generically Dependent Continuant",
    alt_labels=["ICE"],
)


def prop(iri: str, label: str, module: str, definition: str | None = None) -> TermRecord:
    return TermRecord(
        iri=iri,
        id=iri.rsplit("/", 1)[-1],
        url="/applications/" + label.lower().replace(" ", "-") + "-" + module,
        kind="property",
        property_type="datatype",
        label=label,
        ontology_title="Applications",
        ontology_name="Application ontologies",
        module=module,
        definition=definition,
    )


class TestSinglePage(unittest.TestCase):
    def test_reference_page(self) -> None:
        meta = assign_meta([ICE])[ICE.iri]
        self.assertEqual(meta.title, "Information Content Entity (CCO) | Naas Ontology")
        self.assertEqual(meta.description, ICE.definition)
        self.assertEqual(meta.canonical, "https://ontology.naas.ai/cco/information-content-entity")
        self.assertEqual(meta.og_type, "article")
        self.assertEqual(meta.keywords, ["Information Content Entity", "ICE", ICE.iri, "ont00000958"])

    def test_long_definition_is_trimmed(self) -> None:
        record = replace(ICE, definition="word " * 100)
        text = base_description(record)
        self.assertLessEqual(len(text), DESCRIPTION_MAX)
        self.assertTrue(text.endswith("…"))

    def test_short_definition_gets_context(self) -> None:
        record = replace(ICE, definition="A Family composed of parents and their children")
        self.assertEqual(
            base_description(record),
            "A Family composed of parents and their children. Class of the Common Core Ontologies (CCO), "
            "subclass of Generically Dependent Continuant.",
        )

    def test_no_definition_falls_back_to_ontology_and_parent(self) -> None:
        text = base_description(replace(ICE, definition=None))
        self.assertTrue(text.startswith("Information Content Entity is a class of the Common Core Ontologies (CCO)"))
        self.assertIn("subclass of Generically Dependent Continuant", text)

    def test_keywords_are_deduplicated(self) -> None:
        self.assertEqual(keywords(replace(ICE, alt_labels=["information content entity", ""])), keywords(replace(ICE, alt_labels=[])))

    def test_canonical_is_d4_form(self) -> None:
        self.assertEqual(canonical_url("/bfo/entity"), "https://ontology.naas.ai/bfo/entity")
        for bad in ("/bfo/entity/", "/BFO/entity", "/bfo/entity.html", "bfo/entity", "/bfo/caf%C3%A9"):
            with self.subTest(path=bad), self.assertRaises(ValueError):
                canonical_url(bad)

    def test_head_escapes_values(self) -> None:
        meta = assign_meta([replace(ICE, label='A "quoted" {label} <x>')])[ICE.iri]
        head = "\n".join(head_mdx(meta))
        self.assertIn('<title>{"A \\"quoted\\" {label} <x> (CCO) | Naas Ontology"}</title>', head)


class TestUniqueness(unittest.TestCase):
    def test_same_label_is_qualified(self) -> None:
        a = prop("http://x/a/url", "URL", "pubmed", "Canonical PubMed URL for the paper.")
        b = prop("http://x/b/url", "URL", "github", "Repository URL.")
        c = replace(a, iri="http://x/c/url", id="url", url="/applications/url", kind="class", property_type=None, module="web")
        metas = assign_meta([a, b, c])
        self.assertEqual(metas[c.iri].title, "URL (Applications, class) | Naas Ontology")
        self.assertEqual(metas[a.iri].title, "URL (Applications, datatype property, pubmed) | Naas Ontology")
        self.assertEqual(metas[b.iri].title, "URL (Applications, datatype property, github) | Naas Ontology")

    def test_shared_definition_gets_prefix(self) -> None:
        shared = "String representation of the exception raised by the adapter."
        a = prop("http://x/a/error", "error message", "github", shared)
        b = prop("http://x/b/error", "error message", "slack", shared)
        c = prop("http://x/c/text", "error text", "slack", shared)
        metas = assign_meta([a, b, c])
        self.assertEqual(metas[c.iri].description, f"Error text (Applications): {shared}")
        self.assertTrue(metas[a.iri].description.startswith("Error message (Applications, datatype property, github): "))
        self.assertEqual(uniqueness_stats(metas)["duplicate_descriptions"], 0)

    def test_everything_unique(self) -> None:
        records = [prop(f"http://x/{i}/p", "same", f"m{i % 3}", "Same definition.") for i in range(9)]
        stats = uniqueness_stats(assign_meta(records))
        self.assertEqual((stats["duplicate_titles"], stats["duplicate_descriptions"], stats["empty_descriptions"]), (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
