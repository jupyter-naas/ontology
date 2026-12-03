"""Unit tests for generator/iri_map.py and generator/ttl_export.py (ADR 0001 D7, #14).

Run: python -m unittest discover -s generator/tests
Also runs the Node tests of functions/_lib/iri.js (generator/tests/iri.test.mjs)
when `node` (>= 18) is on PATH.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from iri_map import Entry, build_map, collisions, iri_path, route_matches, unrouted  # noqa: E402
from ttl_export import files_by_module, head_lines, rdf_url, ttl_url  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
ROUTES = REPO_ROOT / "site" / "static" / "_routes.json"
NODE_TESTS = Path(__file__).resolve().parent / "iri.test.mjs"

try:
    import rdflib  # noqa: F401

    HAVE_RDFLIB = True
except ImportError:  # the generator's deps live in .cache/pydeps
    HAVE_RDFLIB = False


class TestIriPath(unittest.TestCase):
    def test_naas_namespaces(self) -> None:
        self.assertEqual(iri_path("http://ontology.naas.ai/abi/hasBackingDataSource"), "/abi/hasBackingDataSource")
        self.assertEqual(iri_path("https://ontology.naas.ai/nexus/accent_color"), "/nexus/accent_color")
        self.assertEqual(iri_path("http://ontology.naas.ai/abi/document/PDFToMarkdownProcessor"), "/abi/document/PDFToMarkdownProcessor")

    def test_other_iris(self) -> None:
        for iri in (
            "https://www.commoncoreontologies.org/ont00000958",
            "http://purl.obolibrary.org/obo/BFO_0000001",
            "http://docs.naas.ai/abi/X",
            "http://ontology.naas.ai/abi#Fragment",
            "http://ontology.naas.ai/abi/X?q=1",
            "http://ontology.naas.ai/",
            "http://ontology.naas.ai",
            "http://ontology.naas.ai:8080/abi/X",
            "urn:ontology.naas.ai:abi:X",
        ):
            self.assertIsNone(iri_path(iri), iri)


class TestBuildMap(unittest.TestCase):
    def test_priority_and_sorting(self) -> None:
        got = build_map(
            [
                Entry("/abi", "/ontologies/abi.ttl", "ontology", "http://ontology.naas.ai/abi/Person"),
                Entry("/abi/person", "/ontologies/abi.ttl", "term", "http://ontology.naas.ai/abi/Person"),
                Entry("/abi/agent", "/ontologies/abi.ttl", "individual", "http://ontology.naas.ai/abi/Organization/axa"),
                Entry("/abi/has-x", "/ontologies/abi.ttl", "term", "http://ontology.naas.ai/abi/hasX"),
                Entry("/cco/ice", "/ontologies/cco.ttl", "term", "https://www.commoncoreontologies.org/ont00000958"),
            ]
        )
        self.assertEqual(
            got,
            {
                "/abi/Organization/axa": {"page": "/abi/agent", "ttl": "/ontologies/abi.ttl"},
                "/abi/Person": {"page": "/abi/person", "ttl": "/ontologies/abi.ttl"},
                "/abi/hasX": {"page": "/abi/has-x", "ttl": "/ontologies/abi.ttl"},
            },
        )
        self.assertEqual(list(got), sorted(got, key=lambda k: k.encode()))

    def test_http_and_https_forms_of_one_term(self) -> None:
        same = [
            Entry("/abi/x", "/ontologies/abi.ttl", "term", "http://ontology.naas.ai/abi/X"),
            Entry("/abi/x", "/ontologies/abi.ttl", "term", "https://ontology.naas.ai/abi/X"),
        ]
        self.assertEqual(build_map(same), {"/abi/X": {"page": "/abi/x", "ttl": "/ontologies/abi.ttl"}})
        different = [same[0], Entry("/applications/x", "/ontologies/applications.ttl", "term", "https://ontology.naas.ai/abi/X")]
        with self.assertRaises(SystemExit):
            build_map(different)

    def test_individuals_are_deterministic(self) -> None:
        a = Entry("/abi/b", "/ontologies/abi.ttl", "individual", "http://ontology.naas.ai/abi/i")
        b = Entry("/abi/a", "/ontologies/abi.ttl", "individual", "https://ontology.naas.ai/abi/i")
        self.assertEqual(build_map([a, b]), build_map([b, a]))
        self.assertEqual(build_map([a, b])["/abi/i"]["page"], "/abi/a")


class TestCollisions(unittest.TestCase):
    def test_clash_and_in_place(self) -> None:
        iri_map = {
            "/abi/latitude": {"page": "/abi/latitude", "ttl": "/ontologies/abi.ttl"},
            "/abi/agent": {"page": "/abi/agent-class", "ttl": "/ontologies/abi.ttl"},
            "/abi/Agent": {"page": "/abi/agent-class", "ttl": "/ontologies/abi.ttl"},
            "/abi/guide/": {"page": "/abi/x", "ttl": "/ontologies/abi.ttl"},
        }
        clashes, in_place = collisions(iri_map, ["/abi/latitude", "/abi/agent", "/abi/guide", "/abi/agent-class"])
        self.assertEqual(clashes, ["/abi/agent", "/abi/guide/"])  # case-sensitive: /abi/Agent is fine
        self.assertEqual(in_place, ["/abi/latitude"])


class TestRoutes(unittest.TestCase):
    def test_route_matches(self) -> None:
        self.assertTrue(route_matches("/abi/*", "/abi/hasX"))
        self.assertTrue(route_matches("/abi/*", "/abi/document/PDFToMarkdownProcessor"))
        self.assertFalse(route_matches("/abi/*", "/abi"))
        self.assertFalse(route_matches("/abi/*", "/ABI/x"))
        self.assertTrue(route_matches("/bfo/Continuant", "/bfo/Continuant"))
        self.assertFalse(route_matches("/bfo/Continuant", "/bfo/Continuant/x"))
        self.assertFalse(route_matches("/a.c", "/abc"))

    def test_unrouted(self) -> None:
        routes = {"include": ["/abi/*", "/x/*"], "exclude": ["/abi/static/*"]}
        self.assertEqual(unrouted(["/abi/X", "/x/Y", "/nexus/Z", "/abi/static/A"], routes), ["/abi/static/A", "/nexus/Z"])

    def test_routes_file(self) -> None:
        routes = json.loads(ROUTES.read_text(encoding="utf-8"))
        self.assertEqual(routes["version"], 1)
        rules = routes["include"] + routes["exclude"]
        self.assertLessEqual(len(rules), 100)  # Cloudflare Pages limit
        self.assertTrue(all(len(r) <= 100 for r in rules))
        self.assertEqual(len(rules), len(set(rules)))
        for path in ("/abi/hasBackingDataSource", "/nexus/accent_color", "/x/XOntology", "/abi/Continuant/Agent"):
            self.assertEqual(unrouted([path], routes), [], path)
        # legacy prefixes of #6 stay routed; pages outside the IRI namespaces stay static
        for path in ("/bfo/Continuant", "/cco/Occurrent/Process", "/cco/continuant"):
            self.assertEqual(unrouted([path], routes), [], path)
        for path in ("/", "/abi", "/cco/information-content-entity", "/bfo/continuant", "/iri-map.json", "/ontologies/abi.ttl"):
            self.assertEqual(unrouted([path], routes), [path], path)


class TestTtlExport(unittest.TestCase):
    def test_urls(self) -> None:
        self.assertEqual(ttl_url("DataSourceOntology"), "/ontologies/DataSourceOntology.ttl")
        self.assertEqual(rdf_url("github"), "/ontologies/github.rdf")

    def test_head_lines(self) -> None:
        text = "\n".join(head_lines("bfo-core"))
        self.assertIn('<link rel="alternate" type="text/turtle" href="/ontologies/bfo-core.ttl" />', text)
        self.assertIn('<link rel="alternate" type="application/rdf+xml" href="/ontologies/bfo-core.rdf" />', text)
        self.assertEqual(text.count("<head>"), 1)
        self.assertEqual(text.count("</head>"), 1)

    def test_files_by_module(self) -> None:
        class O:
            def __init__(self, key: str, module_from: str = "file-stem") -> None:
                self.key, self.module_from = key, module_from

        def module_key(rel: str, mode: str) -> str:  # same contract as generate.module_key
            parts = rel.split("/")
            if mode == "parent-of-ontologies" and "ontologies" in parts[:-1]:
                return parts[parts.index("ontologies") - 1]
            return Path(rel).stem

        apps = O("applications", "parent-of-ontologies")
        selected = [
            (O("cco"), "cco/EventOntology.ttl"),
            (O("abi"), "abi/EventOntology.ttl"),
            (O("abi"), "abi/PersonOntology.ttl"),
            (apps, "m/github/ontologies/GithubOntology.ttl"),
            (apps, "m/github/ontologies/processes/Act.ttl"),
            (apps, "m/github/ontologies/GithubOntology.ttl"),
        ]
        self.assertEqual(
            files_by_module(selected, module_key),
            {
                "EventOntology": ["cco/EventOntology.ttl", "abi/EventOntology.ttl"],
                "PersonOntology": ["abi/PersonOntology.ttl"],
                "github": ["m/github/ontologies/GithubOntology.ttl", "m/github/ontologies/processes/Act.ttl"],
            },
        )
        with self.assertRaises(SystemExit):
            files_by_module([(O("abi"), "abi/{{bad}}.ttl")], module_key)

    @unittest.skipUnless(HAVE_RDFLIB, "rdflib is not installed")
    def test_merge_keeps_triples_and_prefixes(self) -> None:
        from rdflib import Graph

        from ttl_export import merge

        a = Graph().parse(data="@prefix abi: <http://ontology.naas.ai/abi/> . abi:A a abi:B . abi:A abi:p [ abi:q 1 ] .", format="turtle")
        b = Graph().parse(data="@prefix abi: <http://example.org/other/> . @prefix x: <http://ontology.naas.ai/x/> . x:C a abi:D .", format="turtle")
        merged = merge([a, b])
        self.assertEqual(len(merged), len(a) + len(b))
        prefixes = dict(merged.namespaces())
        self.assertEqual(str(prefixes["abi"]), "http://ontology.naas.ai/abi/")
        self.assertEqual(str(prefixes["x"]), "http://ontology.naas.ai/x/")
        reparsed = Graph().parse(data=merged.serialize(format="turtle"), format="turtle")
        self.assertEqual(len(reparsed), len(merged))


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class TestFunctionJs(unittest.TestCase):
    def test_node_tests(self) -> None:
        done = subprocess.run(["node", "--test", str(NODE_TESTS)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout[-4000:] + done.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
