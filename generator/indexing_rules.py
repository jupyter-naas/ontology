"""Which term pages search engines should index (issue #15).

A page is either indexed (no robots tag: the default `index, follow`, with
the self-referencing canonical from #10) or marked `noindex, follow`: search
engines don't list it, but still follow its links, and Docusaurus' sitemap
plugin leaves it out of `sitemap.xml`. Rules, first match wins:

1. Hand-written override in `content/overrides/` -> index (`curated`).
2. BFO or CCO term:
   - referenced by at least one abi file outside BFO/CCO -> index (`used-in-abi`);
   - else -> noindex (`upstream-only`): the page adds nothing to the
     official BFO / CCO source.
3. ABI or Applications term:
   - deprecated and not referenced by another abi file -> noindex (`deprecated`);
   - no definition and not referenced by another abi file -> noindex
     (`undefined`): a label and a domain/range table are not worth a search
     result. Fixing the definition in abi indexes the page again;
   - else -> index (`abi-term`).

Pure Python (no rdflib): `facts()` reads the generator's per-term JSON
(`generator/README.md`). `python3 generator/indexing_rules.py measure <build>`
measures thin content on a built site.
"""

from __future__ import annotations

import html
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from statistics import median
from typing import Any

NOINDEX = "noindex, follow"
UPSTREAM = ("bfo", "cco")
TERM_SECTIONS = ("bfo", "cco", "abi", "applications")


@dataclass(frozen=True)
class Facts:
    ontology: str
    has_definition: bool
    relations: int  # parents, children, properties, domain/range, axioms
    abi_uses: int  # abi files (outside BFO/CCO) that reference the term
    curated: bool  # has a content/overrides page
    deprecated: bool = False


@dataclass(frozen=True)
class Decision:
    index: bool
    reason: str


def facts(data: dict[str, Any], abi_uses: int, curated: bool) -> Facts:
    keys = ("parents", "children", "range_of", "restrictions", "equivalent_to",
            "disjoint_with", "domain", "range", "inverse_of")
    relations = sum(len(data.get(k) or []) for k in keys)
    # Inherited properties repeat on every descendant: only declared ones count.
    relations += sum(1 for row in data.get("properties") or [] if row.get("inherited_from") is None)
    return Facts(
        ontology=data["ontology"],
        has_definition=bool(data.get("definition")),
        relations=relations,
        abi_uses=abi_uses,
        curated=curated,
        deprecated=bool(data.get("deprecated")),
    )


def decide(f: Facts) -> Decision:
    if f.curated:
        return Decision(True, "curated")
    if f.ontology in UPSTREAM:
        return Decision(True, "used-in-abi") if f.abi_uses else Decision(False, "upstream-only")
    if f.deprecated and not f.abi_uses:
        return Decision(False, "deprecated")
    if not f.has_definition and not f.abi_uses:
        return Decision(False, "undefined")
    return Decision(True, "abi-term")


# --------------------------------------------------------------------------
# Measurement on a built site
# --------------------------------------------------------------------------

_ARTICLE = re.compile(r"<article[^>]*>(.*)</article>", re.S)
_DROP = re.compile(r"<(script|style|svg|nav|button)[^>]*>.*?</\1>", re.S)
_TAG = re.compile(r"<[^>]+>")
_ROBOTS = re.compile(r'<meta[^>]+name="robots"[^>]+content="([^"]*)"', re.I)
_CANONICAL = re.compile(r'<link[^>]+rel="canonical"[^>]+href="([^"]*)"', re.I)


def page_text(document: str) -> str:
    match = _ARTICLE.search(document)
    body = match.group(1) if match else document
    body = _DROP.sub(" ", body)
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", body))).strip()


def measure(build: Path, thin_words: int = 150) -> dict[str, Any]:
    """Word counts and robots/canonical tags of the term pages of a build."""
    rows = []
    for section in TERM_SECTIONS:
        for path in sorted((build / section).glob("*.html")):
            document = path.read_text(encoding="utf-8", errors="replace")
            robots = _ROBOTS.search(document)
            words = len(page_text(document).split())
            rows.append({
                "section": section,
                "noindex": bool(robots and "noindex" in robots.group(1)),
                "canonical": bool(_CANONICAL.search(document)),
                "words": words,
                "not_defined": "Not defined" in document,
            })
    out: dict[str, Any] = {"pages": len(rows), "thin_threshold_words": thin_words}
    for name, subset in (("all", rows), ("indexed", [r for r in rows if not r["noindex"]]),
                         ("noindex", [r for r in rows if r["noindex"]])):
        words = [r["words"] for r in subset]
        out[name] = {
            "pages": len(subset),
            "median_words": int(median(words)) if words else 0,
            "thin_pages": sum(1 for w in words if w < thin_words),
            "not_defined_pages": sum(1 for r in subset if r["not_defined"]),
            "without_canonical": sum(1 for r in subset if not r["canonical"]),
        }
    out["by_section"] = {
        s: {"pages": sum(1 for r in rows if r["section"] == s),
            "noindex": sum(1 for r in rows if r["section"] == s and r["noindex"])}
        for s in TERM_SECTIONS
    }
    return out


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] != "measure":
        print("usage: python3 generator/indexing_rules.py measure <build dir> [thin word threshold]", file=sys.stderr)
        return 2
    threshold = int(argv[2]) if len(argv) > 2 else 150
    print(json.dumps(measure(Path(argv[1]), threshold), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
