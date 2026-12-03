"""IRI -> page map for dereferenceable ontology.naas.ai IRIs (ADR 0001 D7, #14).

Called by `generate.py` once the pages are written (`finish`). It:

1. maps the path of every IRI in an `ontology.naas.ai` namespace that the
   selected `.ttl` files declare to the page that documents it and to the RDF
   file of its ontology, and writes `site/static/iri-map.json`:

       { "/abi/hasBackingDataSource": { "page": "/abi/has-backing-data-source",
                                        "ttl": "/ontologies/DataSourceOntology.ttl" } }

   sorted by key, compact. The Pages Functions on the IRI namespaces
   (`functions/{abi,nexus,x}/[[path]].js`, via `functions/_lib/iri.js`) fetch it
   as a static asset and answer `303` to the page or to the `.ttl` / `.rdf`
   file of the IRI's module, depending on `Accept`;
2. publishes the RDF file of every module (`ttl_export.py`);
3. fails the build when a doc path equals the path of an IRI documented on
   another page (the Function would shadow the page), or when an IRI path
   isn't routed to a Function by `site/static/_routes.json` (the IRI would
   404). An IRI whose own page has the same path (a lowercase one-word local
   name such as `/abi/latitude`) is allowed: for HTML the Function serves the
   page in place instead of a `303` to itself.

Which IRIs get an entry, by priority:

- **terms** (classes and properties with a page): their page;
- **named individuals** (ADR open question 3): no page of their own, so the
  page of their class, if one of their `rdf:type`s has a page. Otherwise no
  entry, and the IRI answers 404;
- **ontology IRIs** (`owl:Ontology`): the landing page of their ontology key.

IRIs with a fragment (`#`) or a query can't be told apart by the server and
get no entry. The `.ttl` of an entry is the file of the IRI's module: the
term's `module`, or for an individual or an ontology IRI the module of the
first selected file that types it.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ttl_export  # noqa: E402
from redirects import known_pages  # noqa: E402

GENERATOR_DIR = Path(__file__).resolve().parent
STATIC_DIR = GENERATOR_DIR.parent / "site" / "static"
IRI_MAP = STATIC_DIR / "iri-map.json"
ROUTES = STATIC_DIR / "_routes.json"
IRI_HOST = "ontology.naas.ai"

head_lines = ttl_export.head_lines  # used by generate.render_page


def iri_path(iri: str) -> str | None:
    """Path of an IRI in an ontology.naas.ai namespace, else None."""
    parsed = urlparse(iri)
    if parsed.scheme not in ("http", "https") or parsed.hostname != IRI_HOST:
        return None
    if parsed.fragment or parsed.query or "#" in iri or "?" in iri:
        return None
    if parsed.port is not None or parsed.username is not None:
        return None
    path = parsed.path
    if not path.startswith("/") or path == "/" or len(path.strip("/").split("/")[0]) == 0:
        return None
    return path


@dataclass(frozen=True)
class Entry:
    page: str
    ttl: str
    kind: str  # "term" | "individual" | "ontology" (priority order)
    iri: str


PRIORITY = {"term": 0, "individual": 1, "ontology": 2}


def build_map(entries: Iterable[Entry]) -> dict[str, dict[str, str]]:
    """Path -> {page, ttl}. Higher-priority kinds win. Two different targets
    for one path at the same priority (e.g. the http and https forms of one
    IRI documented on two pages) fail the build."""
    chosen: dict[str, Entry] = {}
    for entry in entries:
        path = iri_path(entry.iri)
        if path is None:
            continue
        current = chosen.get(path)
        if current is None or PRIORITY[entry.kind] < PRIORITY[current.kind]:
            chosen[path] = entry
        elif PRIORITY[entry.kind] == PRIORITY[current.kind] and (entry.page, entry.ttl) != (current.page, current.ttl):
            if entry.kind == "term":
                raise SystemExit(
                    f"iri_map: {path} is the path of two terms with different pages: "
                    f"{current.iri} -> {current.page}, {entry.iri} -> {entry.page}"
                )
            if (entry.page, entry.ttl, entry.iri) < (current.page, current.ttl, current.iri):
                chosen[path] = entry  # deterministic choice for individuals / ontologies
    return {path: {"page": e.page, "ttl": e.ttl} for path, e in sorted(chosen.items(), key=lambda kv: kv[0].encode())}


def collisions(iri_map: Mapping[str, Mapping[str, str]], doc_paths: Iterable[str]) -> tuple[list[str], list[str]]:
    """IRI paths equal to a doc path, compared without a trailing slash (D7),
    as (clashes, in_place). `in_place` are the IRIs whose own page has the same
    path (`/abi/latitude` documented at `/abi/latitude`): the Function serves
    that page for HTML instead of redirecting to itself. `clashes` are paths
    shared by an IRI and the page of another resource: the build fails."""
    docs = {p.rstrip("/") or "/" for p in doc_paths}
    clashes, in_place = [], []
    for path, target in iri_map.items():
        key = path.rstrip("/") or "/"
        if key in docs:
            (in_place if target["page"] == key else clashes).append(path)
    return sorted(clashes), sorted(in_place)


def route_matches(pattern: str, path: str) -> bool:
    """Cloudflare Pages `_routes.json` rule: `*` matches any characters,
    slashes included; everything else is literal and case-sensitive."""
    regex = "".join(".*" if c == "*" else re.escape(c) for c in pattern)
    return re.fullmatch(regex, path) is not None


def unrouted(iri_paths: Iterable[str], routes: Mapping[str, Any]) -> list[str]:
    """IRI paths that `_routes.json` doesn't send to a Function."""
    include = list(routes.get("include", []))
    exclude = list(routes.get("exclude", []))
    return sorted(
        p
        for p in iri_paths
        if not any(route_matches(r, p) for r in include) or any(route_matches(r, p) for r in exclude)
    )


# --------------------------------------------------------------------------
# Collecting entries from the loaded site
# --------------------------------------------------------------------------


def site_entries(
    site: Any, selected: Iterable[tuple[Any, str]], module_key: Callable[[str, str], str]
) -> list[Entry]:
    """Entries for the terms, named individuals and ontology IRIs of `site`
    (the loaded `generate.Site`). `selected` is `generate.select_files(...)`
    (claim order), `module_key` is `generate.module_key`."""
    from rdflib import URIRef
    from rdflib.namespace import OWL, RDF

    out: list[Entry] = []
    for term in site.terms.values():
        out.append(Entry(term.url, ttl_export.ttl_url(term.module), "term", str(term.iri)))

    claimed: set[str] = {str(iri) for iri in site.terms}
    for onto, rel in selected:
        ttl = ttl_export.ttl_url(module_key(rel, onto.module_from))
        graph = site.file_graphs[rel]
        for subject in sorted({s for s in graph.subjects(RDF.type, None) if isinstance(s, URIRef)}, key=str):
            iri = str(subject)
            if iri in claimed or iri_path(iri) is None:
                continue
            types = set(site.union.objects(subject, RDF.type))
            if OWL.Ontology in types:
                claimed.add(iri)
                out.append(Entry(f"/{onto.key}", ttl, "ontology", iri))
                continue
            classes = sorted(
                (site.terms[t] for t in types if t in site.terms and site.terms[t].kind == "class"),
                key=lambda t: str(t.iri),
            )
            if OWL.NamedIndividual in types or classes:
                claimed.add(iri)
                if classes:  # ADR open question 3: the page of its class, else 404
                    out.append(Entry(classes[0].url, ttl, "individual", iri))
    return out


def write_map(path: Path, iri_map: Mapping[str, Mapping[str, str]]) -> int:
    text = json.dumps(iri_map, ensure_ascii=False, separators=(",", ":")) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return len(text.encode("utf-8"))


def finish(
    site: Any,
    docs_dir: Path,
    selected: Iterable[tuple[Any, str]],
    module_key: Callable[[str, str], str],
    static_dir: Path = STATIC_DIR,
    routes_path: Path = ROUTES,
) -> None:
    """Hook called by generate.py once the pages are written. `selected` and
    `module_key` are `generate.select_files(...)` and `generate.module_key`."""
    selected = list(selected)
    files = ttl_export.files_by_module(selected, module_key)
    iri_map = build_map(site_entries(site, selected, module_key))

    keys = [o.key for o in site.config.ontologies]
    pages = known_pages(docs_dir, keys, (t.url for t in site.terms.values()))
    clash, in_place = collisions(iri_map, pages)
    if clash:
        raise SystemExit(
            "iri_map: these paths are both the page of another resource and an IRI (ADR 0001 D7); "
            f"give the doc page another slug: {', '.join(clash[:20])}"
        )
    if in_place:
        print(f"iri_map: {len(in_place)} IRIs share the path of their own page (HTML served in place): "
              f"{', '.join(in_place)}", file=sys.stderr)
    missing = [t["page"] for t in iri_map.values() if t["page"] not in pages]
    if missing:
        raise SystemExit(f"iri_map: IRI targets without a page: {', '.join(sorted(set(missing))[:20])}")
    not_routed = unrouted(iri_map, json.loads(routes_path.read_text(encoding="utf-8")))
    if not_routed:
        namespaces = sorted({"/" + p.strip("/").split("/")[0] + "/*" for p in not_routed})
        raise SystemExit(
            f"iri_map: {len(not_routed)} IRI paths are not routed to a Pages Function by {routes_path.name} "
            f"(add {', '.join(namespaces)} and a functions/<namespace>/[[path]].js): {', '.join(not_routed[:10])}"
        )

    size = write_map(static_dir / IRI_MAP.name, iri_map)
    ttl_export.export(site, files, static_dir / "ontologies")
    by_namespace: dict[str, int] = {}
    for p in iri_map:
        ns = "/" + p.strip("/").split("/")[0] + "/"
        by_namespace[ns] = by_namespace.get(ns, 0) + 1
    print(
        f"iri_map: {len(iri_map)} IRIs ({', '.join(f'{k} {v}' for k, v in sorted(by_namespace.items()))}), "
        f"{size // 1024} KiB -> {static_dir / IRI_MAP.name}",
        file=sys.stderr,
    )
