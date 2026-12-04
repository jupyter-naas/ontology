"""Legacy URL redirects and the slug lock (ADR 0001, D5 and D6).

Called by `generate.py` after the pages are generated (`finish(site)`):

1. writes the slug lock `generator/slugs.lock.json` (see `slugs.py`);
2. maps every legacy URL of `generator/legacy-sitemap.xml`, plus the earlier
   paths and removed terms of the lock, to a page of the new site, and writes:
   - `site/static/legacy-redirects.json`: the full map, normalised legacy
     path -> new path, sorted. The Pages Functions on the legacy prefixes
     (`functions/{abi,bfo,cco}/[[path]].js`) serve it with a 301;
   - `site/static/_redirects`: static 301 rules for the legacy URLs outside
     the Function routes, in the slash and no-slash forms.

Every target must be a page of the build; the build fails otherwise.

`legacy-sitemap.xml` is a snapshot of https://ontology.naas.ai/sitemap.xml
taken before the switch to the new URL scheme. Each `<url>` also carries the
term IRI shown on the legacy page (`<legacy:iri>`), so a legacy page goes to
the page of the same term even when its label changed. Recreate it (only
meaningful while the legacy site is still live) with:

    python3 generator/redirects.py snapshot

Normalisation (identical in `functions/_lib/legacy.js`): percent-decode once,
lowercase, collapse repeated `/`, strip one trailing `/` (except the root),
drop the query string and fragment.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping
from urllib.parse import quote, unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from slugs import SlugTerm, slugify, update_lock, write_lock  # noqa: E402

GENERATOR_DIR = Path(__file__).resolve().parent
REPO_ROOT = GENERATOR_DIR.parent
SLUG_LOCK = GENERATOR_DIR / "slugs.lock.json"
LEGACY_SITEMAP = GENERATOR_DIR / "legacy-sitemap.xml"
STATIC_DIR = REPO_ROOT / "site" / "static"
LEGACY_REDIRECTS = STATIC_DIR / "legacy-redirects.json"
REDIRECTS_FILE = STATIC_DIR / "_redirects"

SITE_ORIGIN = "https://ontology.naas.ai"
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
LEGACY_NS = "https://ontology.naas.ai/ns/legacy-sitemap#"

# Legacy hierarchical prefixes, served by the Pages Functions (D6). Matched on
# the normalised (lowercase) path.
FUNCTION_PREFIX = re.compile(r"^/(abi|bfo|cco)/(continuant|occurrent)(/|$)")
# Ontology keys whose whole prefix is (or will be, #14) a Function route:
# `_redirects` doesn't apply there, so renames go to legacy-redirects.json only.
FUNCTION_ONTOLOGIES = {"abi"}
# Cloudflare Pages: at most 2,000 static rules in `_redirects`.
MAX_STATIC_RULES = 2000

# Legacy pages outside the term hierarchy (D6 "Targets").
STATIC_TARGETS = {
    "/markdown-page": "/",
}
# `/category/{x}` pages that duplicate an ontology landing page.
CATEGORY_PREFIX = "/category/"


# --------------------------------------------------------------------------
# Normalisation
# --------------------------------------------------------------------------


def normalise(path: str) -> str:
    """Normalised form of a URL path (D6). Same algorithm as legacy.js."""
    path = path.split("#", 1)[0].split("?", 1)[0]
    path = unquote(path).lower()
    path = re.sub(r"/{2,}", "/", path)
    if len(path) > 1 and path.endswith("/"):
        path = path[:-1]
    return path or "/"


def browser_path(path: str) -> str:
    """A decoded path percent-encoded the way browsers send it."""
    return quote(path, safe="/-._~!$&'()*+,;=:@")


# --------------------------------------------------------------------------
# Legacy inventory
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class LegacyUrl:
    path: str  # as published (percent-encoded), e.g. /cco/Continuant/Quality/
    iri: str | None  # term IRI shown on the legacy page, if any

    @property
    def decoded(self) -> str:
        return unquote(self.path)


def read_legacy_sitemap(path: Path = LEGACY_SITEMAP) -> list[LegacyUrl]:
    root = ET.parse(path).getroot()
    out = []
    for url in root.iter(f"{{{SITEMAP_NS}}}url"):
        loc = url.findtext(f"{{{SITEMAP_NS}}}loc", "").strip()
        iri = (url.findtext(f"{{{LEGACY_NS}}}iri") or "").strip() or None
        out.append(LegacyUrl(urlparse(loc).path or "/", iri))
    return out


_URI_RE = re.compile(r'id="uri"[^>]*>.*?</h3>\s*<p><a href="([^"]+)"', re.S)


def _fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "ontology-legacy-snapshot"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8", "replace")


def snapshot(base: str, out: Path) -> None:
    """Snapshot the live sitemap, with the IRI of every legacy page."""
    sitemap = _fetch(f"{base}/sitemap.xml")
    locs = [loc.strip() for loc in re.findall(r"<loc>(.*?)</loc>", sitemap)]

    def iri_of(loc: str) -> str | None:
        match = _URI_RE.search(_fetch(loc))
        return match.group(1) if match else None

    with ThreadPoolExecutor(max_workers=8) as pool:
        iris = list(pool.map(iri_of, locs))
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f"<!-- Snapshot of {base}/sitemap.xml (legacy URL scheme), the source of the",
        "     legacy redirects (ADR 0001 D6, generator/redirects.py). legacy:iri is the",
        "     term IRI shown on the page, when it shows one. Do not edit by hand. -->",
        f'<urlset xmlns="{SITEMAP_NS}" xmlns:legacy="{LEGACY_NS}">',
    ]
    for loc, iri in zip(locs, iris):
        extra = f"<legacy:iri>{_xml(iri)}</legacy:iri>" if iri else ""
        lines.append(f"  <url><loc>{_xml(loc)}</loc>{extra}</url>")
    lines.append("</urlset>")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"snapshot: {len(locs)} URLs, {sum(1 for i in iris if i)} with an IRI -> {out}", file=sys.stderr)


def _xml(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# --------------------------------------------------------------------------
# Redirect computation (pure, tested)
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class PageTerm:
    iri: str
    ontology: str
    slug: str
    label: str
    kind: str

    @property
    def url(self) -> str:
        return f"/{self.ontology}/{self.slug}"


@dataclass
class Redirects:
    legacy_map: dict[str, str]  # normalised path -> target path
    static_rules: list[tuple[str, str]]  # (source as browsers send it, target)
    methods: Counter[str]


def removed_target(iri: str, lock: Mapping[str, Mapping[str, Any]], terms: Mapping[str, PageTerm]) -> str:
    """Closest surviving parent of a removed term, else its ontology landing (Q4)."""
    entry = lock[iri]
    seen = {iri}
    parent = entry.get("parent")
    while parent and parent not in seen:
        seen.add(parent)
        if parent in terms:
            return terms[parent].url
        parent = (lock.get(parent) or {}).get("parent")
    return f"/{entry['ontology']}"


def compute_redirects(
    legacy: Iterable[LegacyUrl],
    terms: Iterable[PageTerm],
    lock: Mapping[str, Mapping[str, Any]],
    ontology_order: list[str],
) -> Redirects:
    terms_by_iri = {t.iri: t for t in terms}
    by_label: dict[str, list[PageTerm]] = defaultdict(list)
    for t in terms_by_iri.values():
        by_label[slugify(t.label)].append(t)
    rank = {key: i for i, key in enumerate(ontology_order)}

    def by_iri(iri: str | None) -> str | None:
        if not iri:
            return None
        if iri in terms_by_iri:
            return terms_by_iri[iri].url
        if iri in lock:
            return removed_target(iri, lock, terms_by_iri)
        # The legacy pages showed https:// for IRIs declared as http:// (and vice versa).
        swapped = re.sub(r"^https?://", lambda m: "http://" if m.group(0) == "https://" else "https://", iri)
        return by_iri(swapped) if swapped != iri and (swapped in terms_by_iri or swapped in lock) else None

    def by_label_of(segment: str, prefix: str) -> str | None:
        candidates = by_label.get(slugify(segment), [])
        if not candidates:
            return None
        best = min(
            candidates,
            key=lambda t: (t.kind != "class", t.ontology != prefix, rank.get(t.ontology, len(rank)), t.iri),
        )
        return best.url

    legacy = list(legacy)
    iri_of_path: dict[str, str | None] = {}
    for u in legacy:
        key = normalise(u.path)
        if iri_of_path.get(key) and u.iri and iri_of_path[key] != u.iri:
            raise SystemExit(f"redirects: legacy paths normalising to {key} show different IRIs")
        iri_of_path[key] = iri_of_path.get(key) or u.iri
    methods: Counter[str] = Counter()
    memo: dict[str, tuple[str, str]] = {}

    def hierarchical(path: str) -> tuple[str, str]:
        """(target, method) for a normalised `/{onto}/{continuant|occurrent}/...` path."""
        if path not in memo:
            segments = path.strip("/").split("/")
            target = by_iri(iri_of_path.get(path))
            method = "iri"
            if target is None:
                target, method = by_label_of(segments[-1], segments[0]), "label"
            if target is None and len(segments) > 2:
                target, method = hierarchical("/" + "/".join(segments[:-1]))[0], "parent"
            if target is None:
                target, method = f"/{segments[0]}", "landing"
            memo[path] = (target, method)
        return memo[path]

    legacy_map: dict[str, str] = {}
    static: dict[str, str] = {}
    landing_keys = set(ontology_order)
    term_urls = {t.url for t in terms_by_iri.values()}

    def add(source: str, target: str, method: str, static_rule: bool) -> None:
        key = normalise(source)
        if legacy_map.get(key, target) != target:
            raise SystemExit(f"redirects: {source} maps to both {legacy_map[key]} and {target}")
        legacy_map[key] = target
        methods[method] += 1
        if static_rule:
            decoded = unquote(source).rstrip("/") or "/"
            for form in (decoded, decoded + "/"):
                if form != target and form != "//":
                    static[browser_path(form)] = target

    for url in legacy:
        path = normalise(url.path)
        segments = path.strip("/").split("/")
        if FUNCTION_PREFIX.match(path):
            target, method = hierarchical(path)
            add(url.path, target, method, static_rule=False)
        elif path in STATIC_TARGETS:
            add(url.path, STATIC_TARGETS[path], "static", static_rule=True)
        elif path.startswith(CATEGORY_PREFIX) and segments[-1] in landing_keys:
            add(url.path, f"/{segments[-1]}", "category", static_rule=True)
        elif len(segments) == 2 and segments[0] in landing_keys and url.decoded.rstrip("/") not in term_urls:
            # hand-written per-module overview pages, e.g. /applications/Gmail
            # (deleted by #4): the term page with the same slug, else the landing page.
            same = f"/{segments[0]}/{slugify(segments[1])}"
            if same in term_urls:
                add(url.path, same, "label", static_rule=True)
            else:
                add(url.path, f"/{segments[0]}", "landing", static_rule=True)
        elif url.path != "/" and url.path.endswith("/"):
            # trailing-slash form of a page that still exists, e.g. /abi/
            add(url.path, url.path.rstrip("/"), "slash", static_rule=True)
        # else: the page still exists at the same URL (200), nothing to do

    # Legacy folder levels missing from the sitemap, e.g. /bfo/Continuant.
    for key in [k for k in legacy_map if FUNCTION_PREFIX.match(k)]:
        segments = key.strip("/").split("/")
        for depth in range(2, len(segments)):
            ancestor = "/" + "/".join(segments[:depth])
            if ancestor not in legacy_map:
                add(ancestor, hierarchical(ancestor)[0], "ancestor", static_rule=False)

    # Renamed and removed terms of the slug lock (D5).
    for iri in sorted(lock):
        entry = lock[iri]
        target = terms_by_iri[iri].url if iri in terms_by_iri else removed_target(iri, lock, terms_by_iri)
        paths = list(entry.get("previous", []))
        if entry.get("removed"):
            paths.append(f"/{entry['ontology']}/{entry['slug']}")
        for path in paths:
            if path == target:
                continue
            onto = path.strip("/").split("/")[0]
            add(path, target, "lock", static_rule=onto not in FUNCTION_ONTOLOGIES)

    rules = sorted(static.items(), key=lambda r: r[0].encode("utf-8"))
    return Redirects(dict(sorted(legacy_map.items())), rules, methods)


# --------------------------------------------------------------------------
# Known pages (target validation)
# --------------------------------------------------------------------------

_SLUG_RE = re.compile(r"^slug:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", re.M)


def doc_url(docs_dir: Path, path: Path) -> str:
    """URL of a hand-written doc (routeBasePath "/")."""
    text = path.read_text(encoding="utf-8")
    front = text.split("---", 2)[1] if text.startswith("---") else ""
    match = _SLUG_RE.search(front)
    rel = path.relative_to(docs_dir).with_suffix("").as_posix()
    folder = rel.rsplit("/", 1)[0] if "/" in rel else ""
    if match and match.group(1).startswith("/"):
        url = match.group(1)
    elif match:
        url = f"/{folder}/{match.group(1)}" if folder else f"/{match.group(1)}"
    elif path.stem in ("index", "README") or (folder and path.stem == folder.rsplit("/", 1)[-1]):
        url = f"/{folder}"
    else:
        url = f"/{rel}"
    return re.sub(r"/{2,}", "/", url.rstrip("/")) or "/"


def known_pages(docs_dir: Path, generated_keys: Iterable[str], term_urls: Iterable[str]) -> set[str]:
    generated = set(generated_keys)
    pages = {"/", *term_urls}
    for path in sorted(docs_dir.rglob("*.md*")):
        rel = path.relative_to(docs_dir)
        if path.suffix not in (".md", ".mdx") or any(p.startswith("_") for p in rel.parts):
            continue
        if rel.parts[0] in generated and len(rel.parts) > 2:
            continue  # generated term pages: covered by term_urls
        pages.add(doc_url(docs_dir, path))
    return pages


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------


def primary_parents(site: Any) -> dict[str, str | None]:
    """First named rdfs:subClassOf / rdfs:subPropertyOf in IRI order (D3)."""
    from rdflib import URIRef
    from rdflib.namespace import OWL, RDFS

    out: dict[str, str | None] = {}
    for term in site.terms.values():
        predicate = RDFS.subPropertyOf if term.kind == "property" else RDFS.subClassOf
        parents = sorted(
            str(o) for o in site.union.objects(term.iri, predicate) if isinstance(o, URIRef) and o not in (OWL.Thing, term.iri)
        )
        out[str(term.iri)] = parents[0] if parents else None
    return out


def write_redirects_file(path: Path, rules: list[tuple[str, str]], abi_sha: str) -> None:
    if len(rules) > MAX_STATIC_RULES:
        raise SystemExit(f"redirects: {len(rules)} static rules, Cloudflare Pages allows {MAX_STATIC_RULES}")
    lines = [
        "# Generated by generator/redirects.py from generator/legacy-sitemap.xml and",
        f"# generator/slugs.lock.json (abi {abi_sha}). Do not edit by hand.",
        "# Legacy URLs under /{abi,bfo,cco}/{Continuant,Occurrent} are served by the",
        "# Pages Functions from legacy-redirects.json (ADR 0001 D6).",
        *[f"{source} {target} 301" for source, target in rules],
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def finish(site: Any, docs_dir: Path, lock_path: Path = SLUG_LOCK, static_dir: Path = STATIC_DIR) -> None:
    """Hook called by generate.py once the pages are written."""
    terms = [
        PageTerm(str(t.iri), t.ontology.key, t.slug, t.label, t.kind) for t in site.terms.values()
    ]
    slug_terms = [SlugTerm(t.iri, t.ontology, t.label, t.kind) for t in terms]
    lock = update_lock(site.slug_lock, slug_terms, {t.iri: t.slug for t in terms}, primary_parents(site))
    write_lock(lock_path, lock)

    keys = [o.key for o in site.config.ontologies]
    result = compute_redirects(read_legacy_sitemap(), terms, lock, keys)
    pages = known_pages(docs_dir, keys, (t.url for t in terms))
    missing = sorted({t for t in result.legacy_map.values() if t not in pages})
    if missing:
        raise SystemExit(f"redirects: targets without a page: {', '.join(missing[:20])}")

    static_dir.mkdir(parents=True, exist_ok=True)
    text = json.dumps(result.legacy_map, ensure_ascii=False, indent=0)
    (static_dir / LEGACY_REDIRECTS.name).write_text(text + "\n", encoding="utf-8", newline="\n")
    write_redirects_file(static_dir / REDIRECTS_FILE.name, result.static_rules, site.lock["sha"])
    summary = ", ".join(f"{k} {v}" for k, v in sorted(result.methods.items()))
    print(
        f"redirects: {len(result.legacy_map)} legacy paths ({summary}), "
        f"{len(result.static_rules)} static rules in _redirects",
        file=sys.stderr,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    snap = sub.add_parser("snapshot", help="snapshot the live legacy sitemap into legacy-sitemap.xml")
    snap.add_argument("--base", default=SITE_ORIGIN)
    snap.add_argument("--out", type=Path, default=LEGACY_SITEMAP)
    args = parser.parse_args()
    if args.command == "snapshot":
        snapshot(args.base.rstrip("/"), args.out)


if __name__ == "__main__":
    main()
