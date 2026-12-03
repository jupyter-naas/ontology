"""Unit tests for generator/jsonld.py (issue #11, ADR 0001 D2, D3 and D4).

Run: python -m unittest discover -s generator/tests
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import jsonld  # noqa: E402


@dataclass
class Onto:
    key: str
    title: str
    name: str


CCO = Onto("cco", "CCO", "Common Core Ontologies")
ONTOLOGIES = [
    Onto("bfo", "BFO", "Basic Formal Ontology"),
    CCO,
    Onto("abi", "ABI", "Agentic Brain Infrastructure"),
    Onto("applications", "Applications", "Application ontologies"),
]

ICE = {
    "iri": "https://www.commoncoreontologies.org/ont00000958",
    "id": "ont00000958",
    "kind": "class",
    "ontology": "cco",
    "label": "Information Content Entity",
    "url": "/cco/information-content-entity",
    "definition": (
        "A Generically Dependent Continuant that generically depends on some Information Bearing Entity "
        "and stands in relation of aboutness to some Entity."
    ),
    "description": "unused when there is a definition",
    "alt_labels": ["ICE"],
    "breadcrumb": [
        {"iri": "http://purl.obolibrary.org/obo/BFO_0000001", "label": "entity", "ontology": "bfo", "url": "/bfo/entity"},
        {"iri": "http://purl.obolibrary.org/obo/BFO_0000002", "label": "continuant", "ontology": "bfo", "url": "/bfo/continuant"},
        {
            "iri": "http://purl.obolibrary.org/obo/BFO_0000031",
            "label": "generically dependent continuant",
            "ontology": "bfo",
            "url": "/bfo/generically-dependent-continuant",
        },
    ],
}

# Canonical form (D4), optionally followed by a fragment naming a node.
D4 = re.compile(r"https://ontology\.naas\.ai(/|(/[a-z0-9-]+)+)(#[a-z]+)?")


def nodes(doc):
    return {n["@type"]: n for n in doc["@graph"]}


def all_ids_and_urls(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ("@id", "url", "item") and isinstance(item, str):
                yield item
            else:
                yield from all_ids_and_urls(item)
    elif isinstance(value, list):
        for item in value:
            yield from all_ids_and_urls(item)


class TermGraphTest(unittest.TestCase):
    def setUp(self):
        self.doc = jsonld.term_graph(ICE, CCO)
        self.nodes = nodes(self.doc)

    def test_defined_term_fields(self):
        term = self.nodes["DefinedTerm"]
        url = "https://ontology.naas.ai/cco/information-content-entity"
        self.assertEqual(term["@id"], url + "#term")
        self.assertEqual(term["name"], "Information Content Entity")
        self.assertEqual(term["description"], ICE["definition"])
        self.assertEqual(term["termCode"], "ont00000958")
        self.assertEqual(term["identifier"], ICE["iri"])
        self.assertEqual(term["sameAs"], ICE["iri"])
        self.assertEqual(term["url"], url)
        self.assertEqual(term["alternateName"], ["ICE"])
        self.assertEqual(term["inDefinedTermSet"], {"@id": "https://ontology.naas.ai/cco#termset"})

    def test_term_set_reference_node(self):
        termset = self.nodes["DefinedTermSet"]
        self.assertEqual(termset["@id"], "https://ontology.naas.ai/cco#termset")
        self.assertEqual(termset["url"], "https://ontology.naas.ai/cco")
        self.assertEqual(termset["name"], "Common Core Ontologies (CCO)")

    def test_breadcrumb_full_primary_parent_chain(self):
        crumbs = self.nodes["BreadcrumbList"]["itemListElement"]
        self.assertEqual(
            [(c["position"], c["name"], c["item"]) for c in crumbs],
            [
                (1, "CCO", "https://ontology.naas.ai/cco"),
                (2, "Entity", "https://ontology.naas.ai/bfo/entity"),
                (3, "Continuant", "https://ontology.naas.ai/bfo/continuant"),
                (4, "Generically dependent continuant", "https://ontology.naas.ai/bfo/generically-dependent-continuant"),
                (5, "Information Content Entity", "https://ontology.naas.ai/cco/information-content-entity"),
            ],
        )

    def test_breadcrumb_skips_ancestors_without_page(self):
        data = dict(ICE, breadcrumb=[{"iri": "http://example.org/X", "label": "x", "ontology": None, "url": None}, *ICE["breadcrumb"][2:]])
        crumbs = jsonld.breadcrumb_node(data, CCO)["itemListElement"]
        self.assertEqual([c["position"] for c in crumbs], [1, 2, 3])
        self.assertNotIn("x", [c["name"] for c in crumbs])

    def test_root_term_has_two_items(self):
        data = dict(ICE, breadcrumb=[])
        crumbs = jsonld.breadcrumb_node(data, CCO)["itemListElement"]
        self.assertEqual(len(crumbs), 2)

    def test_web_page_links_nodes(self):
        page = self.nodes["WebPage"]
        url = "https://ontology.naas.ai/cco/information-content-entity"
        self.assertEqual(page["@id"], url)
        self.assertEqual(page["url"], url)
        self.assertEqual(page["isPartOf"], {"@id": jsonld.WEBSITE_ID})
        self.assertEqual(page["mainEntity"], {"@id": url + "#term"})
        self.assertEqual(page["breadcrumb"], {"@id": url + "#breadcrumb"})

    def test_all_urls_are_canonical(self):
        for value in all_ids_and_urls(self.doc):
            self.assertRegex(value, D4)

    def test_rejects_non_canonical_paths(self):
        for bad in ("/cco/Information Content Entity", "/cco/x/", "/cco/X"):
            with self.assertRaises(ValueError):
                jsonld.term_graph(dict(ICE, url=bad), CCO)
        with self.assertRaises(ValueError):
            jsonld.term_graph(dict(ICE, breadcrumb=[{"iri": "i", "label": "l", "ontology": "bfo", "url": "/bfo/A b"}]), CCO)

    def test_optional_fields(self):
        data = dict(ICE, definition=None, description="Fallback description.", alt_labels=[])
        term = jsonld.term_node(data, CCO)
        self.assertEqual(term["description"], "Fallback description.")
        self.assertNotIn("alternateName", term)

    def test_long_definition_is_capped(self):
        data = dict(ICE, definition="word " * 400)
        self.assertLessEqual(len(jsonld.term_node(data, CCO)["description"]), jsonld.DESCRIPTION_MAX)


class OutputTest(unittest.TestCase):
    def test_to_json_is_script_safe(self):
        text = jsonld.to_json({"description": "a </script><b> & c"})
        self.assertNotIn("<", text)
        self.assertNotIn(">", text)
        self.assertNotIn("&", text)
        self.assertEqual(json.loads(text), {"description": "a </script><b> & c"})

    def test_head_mdx(self):
        lines = jsonld.head_mdx(ICE, CCO)
        self.assertEqual(lines[0], "")
        self.assertEqual(lines[1], "<head>")
        self.assertEqual(lines[-1], "</head>")
        match = re.fullmatch(r'  <script type="application/ld\+json">\{(.*)\}</script>', lines[2])
        self.assertIsNotNone(match)
        self.assertEqual(json.loads(json.loads(match.group(1))), jsonld.term_graph(ICE, CCO))

    def test_deterministic(self):
        self.assertEqual(jsonld.head_mdx(ICE, CCO), jsonld.head_mdx(dict(ICE), CCO))


class SiteDataTest(unittest.TestCase):
    def test_website_and_organization(self):
        site = {n["@type"]: n for n in jsonld.site_graph()}
        website, org = site["WebSite"], site["Organization"]
        self.assertEqual(website["name"], "Naas Ontology")
        self.assertEqual(website["url"], "https://ontology.naas.ai/")
        self.assertEqual(website["publisher"], {"@id": org["@id"]})
        self.assertEqual((org["name"], org["url"]), ("Naas", "https://naas.ai"))
        action = website["potentialAction"]
        self.assertEqual(action["@type"], "SearchAction")
        self.assertIn("{search_term_string}", action["target"]["urlTemplate"])
        self.assertEqual(action["query-input"], "required name=search_term_string")

    def test_one_term_set_per_ontology(self):
        data = jsonld.site_data(ONTOLOGIES)
        self.assertEqual(sorted(data["sets"]), ["/abi", "/applications", "/bfo", "/cco"])
        for path, node in data["sets"].items():
            self.assertEqual(node["@type"], "DefinedTermSet")
            self.assertEqual(node["url"], "https://ontology.naas.ai" + path)
            self.assertEqual(node["@id"], jsonld.term_set_id(path[1:]))
            self.assertTrue(node["description"])
        for value in all_ids_and_urls(data["sets"]):
            if value != jsonld.ORGANIZATION_ID:  # the publisher, on naas.ai
                self.assertRegex(value, D4)

    def test_write_site_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            jsonld.write_site_data(ONTOLOGIES, Path(tmp))
            written = json.loads((Path(tmp) / jsonld.SITE_DATA_FILE).read_text(encoding="utf-8"))
        self.assertEqual(written, jsonld.site_data(ONTOLOGIES))


if __name__ == "__main__":
    unittest.main()
