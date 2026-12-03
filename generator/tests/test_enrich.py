"""Unit tests for generator/enrich.py and generator/indexing_rules.py (#15).

Run: python -m unittest discover -s generator/tests

The pure-Python parts run everywhere. The parts that need rdflib (Turtle
parsing, the override checks against the abi data) are skipped when rdflib is
not installed (`npm run test:generator` runs before `npm run generate`
installs it).
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import enrich  # noqa: E402
import indexing_rules as rules  # noqa: E402

HAS_RDFLIB = importlib.util.find_spec("rdflib") is not None
REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def facts(**kw) -> rules.Facts:
    base = dict(ontology="cco", has_definition=True, relations=3, abi_uses=0, curated=False)
    base.update(kw)
    return rules.Facts(**base)


class TestIndexingRules(unittest.TestCase):
    def test_upstream_term_without_abi_use_is_noindex(self):
        for onto in ("bfo", "cco"):
            d = rules.decide(facts(ontology=onto))
            self.assertFalse(d.index)
            self.assertEqual(d.reason, "upstream-only")

    def test_upstream_term_used_in_abi_is_indexed(self):
        self.assertEqual(rules.decide(facts(abi_uses=2)), rules.Decision(True, "used-in-abi"))

    def test_curated_wins(self):
        self.assertEqual(rules.decide(facts(curated=True)), rules.Decision(True, "curated"))
        self.assertTrue(rules.decide(facts(ontology="abi", has_definition=False, curated=True)).index)

    def test_abi_term_with_definition_is_indexed(self):
        self.assertEqual(rules.decide(facts(ontology="abi")), rules.Decision(True, "abi-term"))
        self.assertTrue(rules.decide(facts(ontology="applications", relations=0)).index)

    def test_abi_term_without_definition(self):
        self.assertEqual(rules.decide(facts(ontology="abi", has_definition=False)), rules.Decision(False, "undefined"))
        # Used by another abi file: the page has a "Used in ABI" section, keep it.
        self.assertTrue(rules.decide(facts(ontology="abi", has_definition=False, abi_uses=1)).index)

    def test_deprecated(self):
        self.assertEqual(rules.decide(facts(ontology="abi", deprecated=True)), rules.Decision(False, "deprecated"))
        self.assertTrue(rules.decide(facts(ontology="abi", deprecated=True, abi_uses=1)).index)

    def test_facts_count_only_declared_properties(self):
        data = {
            "ontology": "abi", "definition": None, "parents": [], "children": [],
            "properties": [{"inherited_from": {"iri": "x"}}, {"inherited_from": None}],
        }
        f = rules.facts(data, 0, False)
        self.assertEqual(f.relations, 1)
        self.assertFalse(f.has_definition)

    def test_measure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "cco").mkdir()
            (root / "cco" / "a.html").write_text(
                '<html><head><meta name="robots" content="noindex, follow">'
                '<link rel="canonical" href="https://ontology.naas.ai/cco/a"></head>'
                "<body><article><p>one two three</p><script>ignored words</script></article></body></html>",
                encoding="utf-8",
            )
            (root / "cco" / "b.html").write_text(
                "<html><head></head><body><article>" + "word " * 200 + "</article></body></html>",
                encoding="utf-8",
            )
            out = rules.measure(root, thin_words=150)
        self.assertEqual(out["pages"], 2)
        self.assertEqual(out["noindex"]["pages"], 1)
        self.assertEqual(out["noindex"]["median_words"], 3)
        self.assertEqual(out["indexed"]["thin_pages"], 0)
        self.assertEqual(out["indexed"]["without_canonical"], 1)


class TestText(unittest.TestCase):
    def test_heading_id_matches_github_slugger(self):
        self.assertEqual(enrich.heading_id("When to use it"), "when-to-use-it")
        self.assertEqual(enrich.heading_id("Example: Turtle (ABI)"), "example-turtle-abi")

    def test_md_escapes_mdx(self):
        self.assertEqual(enrich.md("a {b} <c> *d*"), r"a &#123;b&#125; &lt;c&gt; \*d\*")

    def test_human_list(self):
        self.assertEqual(enrich.human_list(["a"]), "a")
        self.assertEqual(enrich.human_list(["a", "b", "c"]), "a, b and c")

    def test_glob(self):
        self.assertTrue(enrich.glob_match("libs/naas-abi-cli/x/y.ttl", "libs/naas-abi-cli/**"))
        self.assertFalse(enrich.glob_match("libs/naas-abi/x.ttl", "libs/naas-abi-cli/**"))

    def test_file_category_and_module(self):
        q = "libs/naas-abi-marketplace/naas_abi_marketplace/domains/intelligence/modules/people/ontologies/queries/PeopleSparqlQueries.ttl"
        self.assertEqual(enrich.file_category(q), "queries")
        self.assertEqual(enrich.file_module(q), "people")
        p = "libs/naas-abi/naas_abi/apps/nexus/ontology/processes/search/wikipedia_search_process.ttl"
        self.assertEqual(enrich.file_category(p), "processes")
        self.assertEqual(enrich.file_module(p), "nexus")
        d = "libs/naas-abi-marketplace/naas_abi_marketplace/domains/personnel/graphs/demo/personnel.ttl"
        self.assertEqual(enrich.file_category(d), "data")
        self.assertEqual(enrich.file_module(d), "personnel")
        m = "libs/naas-abi/naas_abi/ontologies/modules/PersonOntology.ttl"
        self.assertEqual(enrich.file_category(m), "modules")
        self.assertEqual(enrich.file_module(m), "naas-abi")


class TestSparql(unittest.TestCase):
    def test_query_iris(self):
        text = """
            PREFIX abi: <http://ontology.naas.ai/abi/>
            PREFIX cco: <https://www.commoncoreontologies.org/>
            SELECT ?p WHERE { ?p a abi:Person ; cco:ont00001808 ?o . ?o a <http://purl.obolibrary.org/obo/BFO_0000015> .
              FILTER(?x != "http://example.org/a:b") }
        """
        found = enrich.query_iris(text, {})
        self.assertIn("http://ontology.naas.ai/abi/Person", found)
        self.assertIn("https://www.commoncoreontologies.org/ont00001808", found)
        self.assertIn("http://purl.obolibrary.org/obo/BFO_0000015", found)
        self.assertFalse(any("example.org" in i for i in found))

    def test_prefix_declarations_are_not_references(self):
        text = "PREFIX cco: <https://www.commoncoreontologies.org/>\nSELECT ?x WHERE { ?x a cco:ont00001262 }"
        self.assertEqual(enrich.query_iris(text, {}), {"https://www.commoncoreontologies.org/ont00001262"})

    def test_file_prefixes_are_fallback(self):
        found = enrich.query_iris("SELECT * WHERE { ?x a bfo:BFO_0000001 }", {"bfo": "http://purl.obolibrary.org/obo/"})
        self.assertEqual(found, {"http://purl.obolibrary.org/obo/BFO_0000001"})

    def test_is_sparql(self):
        self.assertTrue(enrich.is_sparql("SELECT ?x WHERE { ?x ?p ?o }"))
        self.assertFalse(enrich.is_sparql("A process that selects the next step."))


class TestOverrides(unittest.TestCase):
    def test_front_matter(self):
        meta, body = enrich.parse_front_matter('---\niri: "https://x/a"\n# comment\n---\n\nBody\n')
        self.assertEqual(meta, {"iri": "https://x/a"})
        self.assertEqual(body.strip(), "Body")

    def test_headings_skip_code(self):
        body = "### One\n\n```turtle\n### not a heading\n```\n\n### Two\n"
        self.assertEqual(enrich.override_headings(body), ["One", "Two"])

    def test_validate_structure(self):
        o = enrich.Override(Path("x.mdx"), "cco", "x", {"iri": "https://other"}, "## Big heading\n\n### A\n\n### A\n")
        problems = enrich.validate_override(o, "https://www.commoncoreontologies.org/ont1", set())
        self.assertEqual(len(problems), 3)

    @unittest.skipUnless(HAS_RDFLIB, "rdflib not installed")
    def test_validate_code_blocks(self):
        iri = "https://www.commoncoreontologies.org/ont00001262"
        body = (
            "### Turtle\n\n```turtle\n@prefix cco: <https://www.commoncoreontologies.org/> .\n"
            "@prefix ex: <https://example.org/> .\nex:alice a cco:ont00001262 ; cco:ont99999999 ex:bob .\n```\n\n"
            "### SPARQL\n\n```sparql\nPREFIX abi: <http://ontology.naas.ai/abi/>\nSELECT ?p WHERE { ?p a abi:Nope }\n```\n"
        )
        o = enrich.Override(Path("x.mdx"), "cco", "person", {"iri": iri}, body)
        problems = enrich.validate_override(o, iri, {iri})
        self.assertEqual(len(problems), 2)
        self.assertIn("ont99999999", problems[0])
        self.assertIn("abi/Nope", problems[1])
        bad = enrich.Override(Path("x.mdx"), "cco", "person", {"iri": iri}, "```turtle\nnot turtle\n```\n")
        self.assertIn("does not parse", enrich.validate_override(bad, iri, {iri})[0])


class TestPage(unittest.TestCase):
    PAGE = (
        "---\ntitle: x\n---\n\n<head>\n  <title>{\"x\"}</title>\n</head>\n\n"
        'import OntologyClass, {tocFor} from "@site/src/components/OntologyClass";\n'
        'import data from "@site/src/data/ontology/_pages/cco/x.json";\n\n'
        "export const toc = tocFor(data);\n\nexport const ontologyTerm = data;\n\n<OntologyClass data={data} />\n"
    )

    def test_add_sections(self):
        lines = ['<Heading as="h2" id="used-in-abi">Used in ABI</Heading>', "", "- a"]
        page = enrich.add_sections(self.PAGE, lines, [{"value": "Used in ABI", "id": "used-in-abi", "level": 2}])
        self.assertIn('export const toc = [...tocFor(data), {"value": "Used in ABI", "id": "used-in-abi", "level": 2}];', page)
        self.assertIn('import Heading from "@theme/Heading";\nimport OntologyClass', page)
        # The template's component line stays intact (#9 wires the diagram into it).
        self.assertIn("\n<OntologyClass data={data} />\n", page)
        self.assertTrue(page.rstrip().endswith("- a"))
        self.assertEqual(enrich.add_sections(self.PAGE, [], []), self.PAGE)

    def test_add_robots(self):
        page = enrich.add_robots(self.PAGE, rules.NOINDEX)
        self.assertIn('  <meta name="robots" content="noindex, follow" />\n</head>', page)

    def test_toc_line_required(self):
        with self.assertRaises(ValueError):
            enrich.add_sections("no toc", ["x"], [])


@unittest.skipUnless(HAS_RDFLIB, "rdflib not installed")
class TestCommittedOverrides(unittest.TestCase):
    """Every committed override parses, uses ### headings and declares an IRI.
    (That its IRIs are site terms is checked by the generator, which has the
    abi data.)"""

    def test_overrides(self):
        overrides = enrich.load_overrides(REPO_ROOT / "content" / "overrides")
        for (onto, slug), o in overrides.items():
            with self.subTest(override=f"{onto}/{slug}"):
                self.assertIn(onto, rules.TERM_SECTIONS)
                self.assertTrue(o.iri.startswith("http"), "front matter needs an iri")
                problems = enrich.validate_override(o, o.iri, set())
                # Unknown-IRI problems need the abi data; only structure and syntax here.
                self.assertEqual([p for p in problems if "not terms of the site" not in p], [])
                langs = [lang for lang, _ in enrich.code_blocks(o.body)]
                self.assertIn("turtle", langs, "each override has a Turtle example")


if __name__ == "__main__":
    unittest.main()
