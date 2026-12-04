"""Unit tests for generator/redirects.py and functions/_lib/legacy.js (ADR 0001, D6).

Run: python -m unittest discover -s generator/tests
The JavaScript tests need `node` (>= 18) on PATH and are skipped otherwise.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from redirects import (  # noqa: E402
    LegacyUrl,
    PageTerm,
    compute_redirects,
    doc_url,
    known_pages,
    normalise,
    read_legacy_sitemap,
    removed_target,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
LEGACY_JS = REPO_ROOT / "functions" / "_lib" / "legacy.js"
ORDER = ["bfo", "cco", "abi", "applications"]

NORMALISE_CASES = {
    "/cco/Continuant/Generically%20dependent%20continuant/": "/cco/continuant/generically dependent continuant",
    "/cco/Continuant/Generically dependent continuant": "/cco/continuant/generically dependent continuant",
    "/CCO//Continuant///Quality": "/cco/continuant/quality",
    "/bfo/Continuant?x=1#top": "/bfo/continuant",
    "/": "/",
    "//": "/",
    "/a%2Fb": "/a/b",
    "/a%2520b": "/a%20b",  # decoded once only
}


def page(iri: str, ontology: str, slug: str, label: str, kind: str = "class") -> PageTerm:
    return PageTerm(iri, ontology, slug, label, kind)


BFO_CONTINUANT = page("http://purl.obolibrary.org/obo/BFO_0000002", "bfo", "continuant", "continuant")
BFO_GDC = page("http://purl.obolibrary.org/obo/BFO_0000031", "bfo", "generically-dependent-continuant", "generically dependent continuant")
CCO_ICE = page("https://www.commoncoreontologies.org/ont00000958", "cco", "information-content-entity", "Information Content Entity")
ABI_BRAND = page("http://ontology.naas.ai/abi/Brand", "applications", "brand", "Brand")
TERMS = [BFO_CONTINUANT, BFO_GDC, CCO_ICE, ABI_BRAND]

GDC = "/cco/Continuant/Generically%20dependent%20continuant"
LEGACY = [
    LegacyUrl("/", None),
    LegacyUrl("/search", None),
    LegacyUrl("/markdown-page", None),
    LegacyUrl("/cco/", None),
    LegacyUrl("/category/cco", None),
    LegacyUrl("/category/guides", None),
    LegacyUrl("/applications/Gmail", None),
    LegacyUrl("/applications/Brand", None),
    LegacyUrl("/cco/Continuant", BFO_CONTINUANT.iri),
    LegacyUrl(GDC + "/", BFO_GDC.iri),
    LegacyUrl(GDC + "/Information%20content%20entity", CCO_ICE.iri),
    # declared as http:// in abi, shown as https:// on the legacy page
    LegacyUrl("/abi/Continuant/Generically%20dependent%20continuant/Brand", "https://ontology.naas.ai/abi/Brand"),
    # removed from abi: the IRI and the label are gone, so the legacy parent wins
    LegacyUrl("/abi/Continuant/Generically%20dependent%20continuant/Ai%20agent", "https://ontology.naas.ai/abi/AIAgent"),
    # new IRI, same label
    LegacyUrl(GDC + "/Information%20content%20entity/ICE", "https://example.org/gone"),
]


class TestNormalise(unittest.TestCase):
    def test_cases(self) -> None:
        for path, want in NORMALISE_CASES.items():
            with self.subTest(path=path):
                self.assertEqual(normalise(path), want)


class TestComputeRedirects(unittest.TestCase):
    def setUp(self) -> None:
        terms = TERMS + [page("http://x/ice", "cco", "ice", "ICE")]
        self.result = compute_redirects(LEGACY, terms, {}, ORDER)
        self.map = self.result.legacy_map
        self.rules = dict(self.result.static_rules)

    def test_hierarchical_urls_go_to_the_defining_ontology(self) -> None:
        self.assertEqual(self.map["/cco/continuant"], "/bfo/continuant")
        self.assertEqual(self.map["/cco/continuant/generically dependent continuant"], "/bfo/generically-dependent-continuant")
        self.assertEqual(
            self.map["/cco/continuant/generically dependent continuant/information content entity"],
            "/cco/information-content-entity",
        )

    def test_missing_folder_levels_are_added(self) -> None:
        self.assertEqual(self.map["/abi/continuant"], "/bfo/continuant")
        self.assertEqual(self.map["/abi/continuant/generically dependent continuant"], "/bfo/generically-dependent-continuant")

    def test_http_https_iri_variants_match(self) -> None:
        self.assertEqual(self.map["/abi/continuant/generically dependent continuant/brand"], "/applications/brand")

    def test_removed_term_goes_to_the_closest_legacy_parent(self) -> None:
        # /abi/Continuant/Generically dependent continuant is not in the sitemap: its
        # label still resolves to the BFO class.
        self.assertEqual(
            self.map["/abi/continuant/generically dependent continuant/ai agent"], "/bfo/generically-dependent-continuant"
        )
        self.assertEqual(self.result.methods["parent"], 1)

    def test_label_fallback(self) -> None:
        self.assertEqual(
            self.map["/cco/continuant/generically dependent continuant/information content entity/ice"], "/cco/ice"
        )

    def test_hierarchical_urls_are_not_static_rules(self) -> None:
        self.assertFalse([s for s in self.rules if "Continuant" in s])

    def test_static_rules_have_both_slash_forms(self) -> None:
        self.assertEqual(self.rules["/markdown-page"], "/")
        self.assertEqual(self.rules["/markdown-page/"], "/")
        self.assertEqual(self.rules["/category/cco"], "/cco")
        self.assertEqual(self.rules["/category/cco/"], "/cco")
        self.assertEqual(self.rules["/applications/Gmail"], "/applications")
        self.assertEqual(self.rules["/applications/Brand/"], "/applications/brand")

    def test_landing_slash_form_only(self) -> None:
        self.assertEqual(self.rules["/cco/"], "/cco")
        self.assertNotIn("/cco", self.rules)

    def test_unchanged_pages_have_no_rule(self) -> None:
        for path in ("/", "/search", "/category/guides"):
            with self.subTest(path=path):
                self.assertNotIn(normalise(path), self.map)
                self.assertNotIn(path, self.rules)

    def test_no_rule_targets_itself(self) -> None:
        for source, target in self.result.static_rules:
            self.assertNotEqual(source, target)

    def test_rules_are_sorted_bytewise(self) -> None:
        sources = [s for s, _ in self.result.static_rules]
        self.assertEqual(sources, sorted(sources, key=lambda s: s.encode()))

    def test_conflicting_targets_fail(self) -> None:
        legacy = [LegacyUrl("/cco/Continuant/X", BFO_CONTINUANT.iri), LegacyUrl("/cco/continuant/x/", CCO_ICE.iri)]
        with self.assertRaises(SystemExit):
            compute_redirects(legacy, TERMS, {}, ORDER)


class TestLockRedirects(unittest.TestCase):
    LOCK = {
        "http://x/renamed": {"ontology": "cco", "slug": "new", "label": "New", "parent": None, "previous": ["/cco/old"]},
        "http://x/abi-renamed": {"ontology": "abi", "slug": "new", "label": "New", "parent": None, "previous": ["/abi/old"]},
        "http://x/gone": {"ontology": "cco", "slug": "gone", "label": "Gone", "parent": "http://x/gone-parent", "previous": [], "removed": True},
        "http://x/gone-parent": {"ontology": "cco", "slug": "gone-parent", "label": "P", "parent": CCO_ICE.iri, "previous": [], "removed": True},
        "http://x/orphan": {"ontology": "abi", "slug": "orphan", "label": "O", "parent": None, "previous": [], "removed": True},
    }
    TERMS = TERMS + [page("http://x/renamed", "cco", "new", "New"), page("http://x/abi-renamed", "abi", "new", "New")]

    def test_removed_target_follows_parents(self) -> None:
        terms = {t.iri: t for t in self.TERMS}
        self.assertEqual(removed_target("http://x/gone", self.LOCK, terms), "/cco/information-content-entity")
        self.assertEqual(removed_target("http://x/orphan", self.LOCK, terms), "/abi")

    def test_lock_redirects(self) -> None:
        result = compute_redirects([], self.TERMS, self.LOCK, ORDER)
        rules = dict(result.static_rules)
        self.assertEqual(result.legacy_map["/cco/old"], "/cco/new")
        self.assertEqual(rules["/cco/old"], "/cco/new")
        self.assertEqual(rules["/cco/old/"], "/cco/new")
        self.assertEqual(rules["/cco/gone"], "/cco/information-content-entity")
        self.assertEqual(rules["/cco/gone-parent"], "/cco/information-content-entity")
        # /abi/* is a Function route (#14): legacy-redirects.json only.
        self.assertEqual(result.legacy_map["/abi/old"], "/abi/new")
        self.assertEqual(result.legacy_map["/abi/orphan"], "/abi")
        self.assertNotIn("/abi/old", rules)


class TestKnownPages(unittest.TestCase):
    def test_doc_urls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp)
            files = {
                "ontology-essentials/introduction.md": "---\nslug: /\n---\n# x",
                "guides/modeling-conventions.md": "---\ntitle: x\n---\n# x",
                "cco/index.md": "---\ntitle: CCO\n---\n",
                "cco/a/b/b.mdx": "---\nslug: \"/cco/b\"\n---\n",
                "_partial.md": "x",
                "guides/rel.md": "---\nslug: relative\n---\n",
            }
            for rel, text in files.items():
                (docs / rel).parent.mkdir(parents=True, exist_ok=True)
                (docs / rel).write_text(text, encoding="utf-8")
            self.assertEqual(doc_url(docs, docs / "guides/rel.md"), "/guides/relative")
            pages = known_pages(docs, ["cco"], ["/cco/b"])
            self.assertEqual(pages, {"/", "/guides/modeling-conventions", "/cco", "/cco/b", "/guides/relative"})


class TestLegacySitemap(unittest.TestCase):
    def test_snapshot_is_readable(self) -> None:
        urls = read_legacy_sitemap()
        self.assertEqual(len(urls), 1441)
        self.assertTrue(all(u.path.startswith("/") for u in urls))
        with_iri = [u for u in urls if u.iri]
        self.assertGreater(len(with_iri), 1400)


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class TestLegacyJs(unittest.TestCase):
    def run_js(self, body: str) -> object:
        source = LEGACY_JS.read_text(encoding="utf-8")
        script = (
            f"const m = await import('data:text/javascript,' + encodeURIComponent({json.dumps(source)}));\n"
            f"const out = await (async () => {{ {body} }})();\n"
            "console.log(JSON.stringify(out));"
        )
        done = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True)
        return json.loads(done.stdout)

    def test_normalise_matches_python(self) -> None:
        got = self.run_js(f"return {json.dumps(list(NORMALISE_CASES))}.map(m.normalise);")
        self.assertEqual(got, [normalise(p) for p in NORMALISE_CASES])

    def test_invalid_escape_is_not_a_legacy_url(self) -> None:
        self.assertIsNone(self.run_js("return m.normalise('/cco/%E0%A4%A');"))

    def test_redirect(self) -> None:
        got = self.run_js(
            """
            const map = {"/cco/continuant/quality": "/bfo/quality", "/bfo/continuant": "/bfo/continuant"};
            const res = (u, method = "GET") => m.legacyRedirect(new Request(u, {method}), map);
            const r = res("https://preview.example/cco/Continuant/Quality/?utm=1");
            return {
              status: r.status,
              location: r.headers.get("location"),
              lower: res("https://x.example/cco/continuant/quality").headers.get("location"),
              self: res("https://x.example/bfo/continuant"),
              legacyCase: res("https://x.example/bfo/Continuant").headers.get("location"),
              unknown: res("https://x.example/cco/Continuant/Nope"),
              post: res("https://x.example/cco/Continuant/Quality", "POST"),
            };
            """
        )
        self.assertEqual(
            got,
            {
                "status": 301,
                "location": "https://preview.example/bfo/quality?utm=1",
                "lower": "https://x.example/bfo/quality",
                "self": None,
                "legacyCase": "https://x.example/bfo/continuant",
                "unknown": None,
                "post": None,
            },
        )

    def test_handler_falls_through_to_next(self) -> None:
        got = self.run_js(
            """
            const next = async () => new Response("static", {status: 200});
            const a = await m.handleLegacy({request: new Request("https://x.example/cco/Continuant/Nope"), next}, {});
            return [a.status, await a.text()];
            """
        )
        self.assertEqual(got, [200, "static"])


if __name__ == "__main__":
    unittest.main()
