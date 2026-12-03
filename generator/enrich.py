"""Page enrichment for the generated term pages (issue #15, thin content).

Adds what is specific to Naas to a class or property page, after the
`<OntologyClass>` body written by the page template (#8):

- **Used in ABI**: the abi `.ttl` files that reference the term, grouped into
  ontology modules, processes, SPARQL queries and example data, with how each
  one uses it (subclasses, domain or range of a property, restrictions,
  queries, individuals). Derived from the pinned abi checkout only; nothing is
  written by hand.
- **Modeling guide**: hand-written editorial content from
  `content/overrides/{ontology}/{slug}.mdx` (examples, usage notes, Turtle and
  SPARQL). Every IRI used in its Turtle and SPARQL blocks must be a term of
  the site, or the build fails (no invented terms).
- **Indexing**: `<meta name="robots" content="noindex, follow">` on the pages
  that `indexing_rules.decide` marks as thin. Docusaurus' sitemap plugin
  leaves those pages out of `sitemap.xml`.

Hooks in `generate.py`: `apply(builder, term, data, page)` for every page
(returns the page MDX), then `finish(builder)` once, which prints the counts
and writes `site/src/data/ontology/_enrich/report.json` (build output).

Rules and formats are documented in `content/README.md`.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import indexing_rules  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
OVERRIDES_DIR = REPO_ROOT / "content" / "overrides"
REPORT_PATH = Path("_enrich") / "report.json"
STATE_ATTR = "_enrich_state"

# abi files that are not evidence of use: the BFO and CCO sources themselves,
# abi's vendored copies of them (`ontologies/imports`), code templates, and
# NaasAbiOntology.ttl, which concatenates `ontologies/processes/*.ttl` (the
# process files are counted instead, so nothing is counted twice).
USAGE_EXCLUDE = (
    "libs/naas-abi-core/naas_abi_core/modules/bfo/**",
    "libs/naas-abi-core/naas_abi_core/modules/cco/**",
    "libs/naas-abi/naas_abi/ontologies/imports/**",
    "libs/naas-abi/naas_abi/ontologies/modules/NaasAbiOntology.ttl",
    "libs/naas-abi-cli/**",
)

# (key, H3 heading). Heading texts are unique on a term page: the template's
# own headings are Hierarchy, Properties, Logical axioms, Notes, Examples, ...
CATEGORIES = (
    ("modules", "In ontology modules"),
    ("processes", "In processes"),
    ("queries", "In SPARQL queries"),
    ("data", "In example data"),
)
# Caps keep the MDX (and the page bundle) small on hub classes.
FILES_PER_CATEGORY_MAX = 8
NAMES_PER_RELATION_MAX = 5

USED_HEADING = ("used-in-abi", "Used in ABI")
GUIDE_HEADING = ("modeling-guide", "Modeling guide")
TOC_LINE = "export const toc = tocFor(data);"
HEADING_IMPORT = 'import Heading from "@theme/Heading";'
H2_STYLE = "{{marginTop: '2.5rem', marginBottom: '1rem', fontSize: '1.5rem', lineHeight: '2rem'}}"
H3_STYLE = "{{marginTop: '1.5rem', fontSize: '1.125rem'}}"

# Namespaces whose IRIs must be site terms when used in an override.
CHECKED_NAMESPACES = (
    "http://purl.obolibrary.org/obo/BFO_",
    "https://www.commoncoreontologies.org/",
    "http://ontology.naas.ai/",
)


# --------------------------------------------------------------------------
# Text helpers (same escaping rules as generate.md)
# --------------------------------------------------------------------------

_MD_SPECIAL = re.compile(r"([\\`*_\[\]#|~!$])")
_MDX_ENTITIES = {"&": "&amp;", "<": "&lt;", ">": "&gt;", "{": "&#123;", "}": "&#125;"}


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(text))).strip()


def md(text: str) -> str:
    """Escape plain text for inline MDX."""
    text = _MD_SPECIAL.sub(r"\\\1", clean(text))
    return re.sub(r"[&<>{}]", lambda m: _MDX_ENTITIES[m.group(0)], text)


def upper_first(text: str) -> str:
    return text[:1].upper() + text[1:]


def heading_id(text: str) -> str:
    """Anchor Docusaurus gives a Markdown heading (github-slugger rules)."""
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def glob_match(path: str, pattern: str) -> bool:
    regex = re.escape(pattern).replace(r"\*\*", "\0").replace(r"\*", "[^/]*").replace("\0", ".*")
    return re.fullmatch(regex, path) is not None


def human_list(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def plural(n: int, word: str, many: str | None = None) -> str:
    return f"{n} {word if n == 1 else (many or word + 's')}"


# --------------------------------------------------------------------------
# Usage index
# --------------------------------------------------------------------------

# Relation kinds, in display order: (key, phrase before the names).
RELATIONS = (
    ("subclass", "subclassed by"),
    ("subproperty", "specialised by"),
    ("axiom", "in the axioms of"),
    ("domain", "domain of"),
    ("range", "range of"),
    ("query", "queried by"),
)


@dataclass
class FileUsage:
    """How one abi file uses one term."""

    path: str
    category: str
    module: str
    relations: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    individuals: int = 0
    statements: int = 0
    mentions: int = 0

    def weight(self) -> int:
        return sum(len(v) for v in self.relations.values()) + self.individuals + self.statements + self.mentions


def file_category(path: str) -> str:
    parts = path.split("/")
    stem = Path(path).stem
    if "queries" in parts or stem.endswith("SparqlQueries") or stem.endswith("Queries"):
        return "queries"
    if "processes" in parts:
        return "processes"
    if "graphs" in parts or stem.endswith("-instances") or stem.endswith("_instances"):
        return "data"
    return "modules"


def file_module(path: str) -> str:
    """Short name of the abi module that holds a file: the directory above
    `ontologies/` (or `ontology/`), e.g. `people`, `nexus`, `agent`."""
    parts = path.split("/")
    for marker in ("ontologies", "ontology", "graphs"):
        if marker in parts[:-1]:
            i = parts.index(marker)
            if i > 0:
                name = parts[i - 1]
                return {"naas_abi": "naas-abi"}.get(name, name)
    return parts[0]


_SPARQL = re.compile(r"\b(SELECT|CONSTRUCT|ASK|DESCRIBE|INSERT|DELETE)\b", re.I)
_PREFIX_DECL = re.compile(r"PREFIX\s+([A-Za-z][\w-]*)?:\s*<([^>\s]+)>", re.I)
_PREFIXED = re.compile(r"(?<![\w<?$/#.])([A-Za-z][\w-]*)?:([A-Za-z_][\w-]*)")
_FULL_IRI = re.compile(r"<(https?://[^>\s]+)>")


def query_iris(text: str, prefixes: dict[str, str]) -> set[str]:
    """IRIs a SPARQL text refers to (prefixed names and full IRIs)."""
    local = dict(prefixes)
    for prefix, ns in _PREFIX_DECL.findall(text):
        local[prefix or ""] = ns
    body = _PREFIX_DECL.sub(" ", text)
    found = set(_FULL_IRI.findall(body))
    for prefix, name in _PREFIXED.findall(body):
        ns = local.get(prefix or "")
        if ns:
            found.add(ns + name)
    return found


def is_sparql(text: str) -> bool:
    return "{" in text and _SPARQL.search(text) is not None


def build_usage(site: Any) -> dict[str, dict[str, FileUsage]]:
    """`{term IRI: {abi path: FileUsage}}` for every term with a page."""
    from rdflib import BNode, Graph, Literal, URIRef
    from rdflib.collection import Collection
    from rdflib.namespace import OWL, RDF, RDFS, SKOS

    describe = (RDFS.label, SKOS.prefLabel, SKOS.definition, URIRef("http://purl.obolibrary.org/obo/IAO_0000115"))
    declare_types = {OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty, OWL.Ontology,
                     OWL.NamedIndividual, RDFS.Class, RDF.Property, OWL.Restriction}
    terms = {str(i) for i in site.terms}
    usage: dict[str, dict[str, FileUsage]] = defaultdict(dict)

    paths = sorted(
        (p.relative_to(site.checkout).as_posix() for p in site.checkout.rglob("*.ttl") if ".git" not in p.parts),
        key=lambda s: s.encode("utf-8"),
    )
    for rel in paths:
        if any(glob_match(rel, pattern) for pattern in USAGE_EXCLUDE):
            continue
        graph = site.file_graphs.get(rel)
        if graph is None:
            graph = Graph()
            try:
                graph.parse(site.checkout / rel, format="turtle")
            except Exception as exc:  # rdflib raises many exception types
                print(f"enrich: skipping {rel}: {type(exc).__name__}", file=sys.stderr)
                continue
        category, module = file_category(rel), file_module(rel)
        described = {str(s) for p in describe for s in graph.subjects(p, None) if isinstance(s, URIRef)}
        prefixes = {p: str(ns) for p, ns in graph.namespaces()}

        def entry(iri: str) -> FileUsage | None:
            if iri not in terms or iri in described:
                return None
            found = usage[iri].get(rel)
            if found is None:
                found = usage[iri][rel] = FileUsage(rel, category, module)
            return found

        def inner(node: Any, depth: int = 0) -> set[str]:
            """Named IRIs inside an anonymous class expression."""
            out: set[str] = set()
            if depth > 12:
                return out
            for _, p, o in graph.triples((node, None, None)):
                if p == RDF.type:
                    continue
                if isinstance(o, URIRef):
                    out.add(str(o))
                elif isinstance(o, BNode):
                    out |= inner(o, depth + 1)
            return out

        def members(node: Any) -> set[str]:
            if isinstance(node, URIRef):
                return {str(node)}
            if isinstance(node, BNode):
                union = graph.value(node, OWL.unionOf)
                if union is not None:
                    try:
                        return {str(m) for m in Collection(graph, union) if isinstance(m, URIRef)}
                    except Exception:
                        return set()
            return set()

        for s, p, o in graph:
            subject = str(s) if isinstance(s, URIRef) else None
            if p == RDF.type:
                if isinstance(o, URIRef) and o not in declare_types and subject:
                    if (e := entry(str(o))) is not None:
                        e.individuals += 1
                continue
            if p in (RDFS.subClassOf, OWL.equivalentClass) and subject:
                if isinstance(o, URIRef) and p == RDFS.subClassOf:
                    if (e := entry(str(o))) is not None and str(o) != subject:
                        e.relations["subclass"].add(subject)
                elif isinstance(o, BNode) or p == OWL.equivalentClass:
                    for iri in inner(o) if isinstance(o, BNode) else {str(o)}:
                        if iri != subject and (e := entry(iri)) is not None:
                            e.relations["axiom"].add(subject)
                continue
            if p == RDFS.subPropertyOf and subject and isinstance(o, URIRef):
                if (e := entry(str(o))) is not None and str(o) != subject:
                    e.relations["subproperty"].add(subject)
                continue
            if p in (RDFS.domain, RDFS.range) and subject:
                kind = "domain" if p == RDFS.domain else "range"
                for iri in members(o):
                    if (e := entry(iri)) is not None:
                        e.relations[kind].add(subject)
                continue
            if isinstance(o, Literal):
                text = str(o)
                if len(text) > 30 and is_sparql(text):
                    name = graph.value(s, RDFS.label) if subject else None
                    name = clean(name) if name is not None else (local(subject) if subject else "unnamed query")
                    for iri in query_iris(text, prefixes):
                        if (e := entry(iri)) is not None:
                            e.relations["query"].add(name)
            if str(p) in terms and subject:
                if (e := entry(str(p))) is not None:
                    e.statements += 1
            if isinstance(o, URIRef) and str(o) != subject and p not in (OWL.imports,):
                if (e := entry(str(o))) is not None:
                    e.mentions += 1
    return usage


# --------------------------------------------------------------------------
# Overrides (content/overrides/{ontology}/{slug}.mdx)
# --------------------------------------------------------------------------


@dataclass
class Override:
    path: Path
    ontology: str
    slug: str
    meta: dict[str, str]
    body: str

    @property
    def iri(self) -> str:
        return self.meta.get("iri", "")


def parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    """`key: value` front matter (one line per key, optional quotes)."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError("unterminated front matter")
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ValueError(f"bad front matter line: {line!r}")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        meta[key.strip()] = value
    return meta, text[end + 5 :]


def load_overrides(root: Path = OVERRIDES_DIR) -> dict[tuple[str, str], Override]:
    out: dict[tuple[str, str], Override] = {}
    if not root.exists():
        return out
    for path in sorted(root.glob("*/*.mdx")):
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        out[(path.parent.name, path.stem)] = Override(path, path.parent.name, path.stem, meta, body.strip() + "\n")
    return out


_FENCE = re.compile(r"^```(\w+)[^\n]*\n(.*?)^```\s*$", re.M | re.S)


def code_blocks(body: str) -> list[tuple[str, str]]:
    return [(lang.lower(), code) for lang, code in _FENCE.findall(body)]


def override_headings(body: str) -> list[str]:
    """H3 headings of an override body, outside code blocks."""
    stripped = _FENCE.sub("", body)
    return [m.group(1).strip() for m in re.finditer(r"^### (.+)$", stripped, re.M)]


def checked_iris(iris: Iterable[str]) -> set[str]:
    return {i for i in iris if i.startswith(CHECKED_NAMESPACES)}


def turtle_iris(code: str) -> set[str]:
    from rdflib import Graph, URIRef

    graph = Graph()
    graph.parse(data=code, format="turtle")
    return {str(n) for triple in graph for n in triple if isinstance(n, URIRef)}


_TERM_LINK = re.compile(r"\]\((/(?:bfo|cco|abi|applications)/[^)#\s]*)")


def validate_override(
    override: Override, term_iri: str, known: set[str], known_urls: set[str] | None = None
) -> list[str]:
    """Problems with an override (empty when it is fine). `known` holds the
    IRIs of the site's terms, `known_urls` their page paths (links are not
    checked when it is None)."""
    problems = []
    if known_urls is not None:
        broken = sorted({u for u in _TERM_LINK.findall(_FENCE.sub("", override.body)) if u not in known_urls})
        if broken:
            problems.append(f"links to pages that don't exist: {', '.join(broken)}")
    if override.iri != term_iri:
        problems.append(f"front matter iri {override.iri!r} is not the IRI of the page ({term_iri})")
    if re.search(r"^#{1,2} ", _FENCE.sub("", override.body), re.M):
        problems.append("use ### headings only (the page provides the H1 and H2)")
    ids = [heading_id(h) for h in override_headings(override.body)]
    if len(ids) != len(set(ids)):
        problems.append("two H3 headings have the same text")
    for lang, code in code_blocks(override.body):
        try:
            if lang == "turtle":
                iris = turtle_iris(code)
            elif lang == "sparql":
                iris = query_iris(code, {})
            else:
                continue
        except Exception as exc:  # rdflib parse errors
            problems.append(f"{lang} block does not parse: {exc}")
            continue
        unknown = sorted(checked_iris(iris) - known)
        if unknown:
            problems.append(f"{lang} block uses IRIs that are not terms of the site: {', '.join(unknown)}")
    return problems


# --------------------------------------------------------------------------
# Rendering
# --------------------------------------------------------------------------


def h2(hid: str, title: str) -> str:
    return f"<Heading as=\"h2\" id=\"{hid}\" style={H2_STYLE}>{md(title)}</Heading>"


def h3(hid: str, title: str) -> str:
    return f"<Heading as=\"h3\" id=\"{hid}\" style={H3_STYLE}>{md(title)}</Heading>"


def name_link(site: Any, iri: str) -> str:
    from rdflib import URIRef

    term = site.terms.get(URIRef(iri))
    if term is not None:
        return f"[{md(upper_first(term.label))}]({term.url})"
    return md(upper_first(site.term_label(URIRef(iri))))


def local(iri: str) -> str:
    return iri.rstrip("/#").rsplit("/", 1)[-1].rsplit("#", 1)[-1]


def describe_file(site: Any, use: FileUsage) -> str:
    parts = []
    for kind, phrase in RELATIONS:
        names = sorted(use.relations.get(kind, ()))
        if not names:
            continue
        if kind == "query":
            shown = sorted({f"`{n.replace('`', '')}`" for n in names}, key=str.casefold)
        else:
            shown = sorted({name_link(site, n) for n in names}, key=str.casefold)
        more = len(shown) - NAMES_PER_RELATION_MAX
        shown = shown[:NAMES_PER_RELATION_MAX] + ([f"{more} more"] if more > 0 else [])
        parts.append(f"{phrase} {human_list(shown)}")
    if use.individuals:
        parts.append(f"{plural(use.individuals, 'individual')} typed with it")
    if use.statements:
        parts.append(f"used in {plural(use.statements, 'statement')}")
    if not parts and use.mentions:
        parts.append(f"referenced {plural(use.mentions, 'time')}")
    return "; ".join(parts)


def source_url(site: Any, path: str) -> str:
    return site.config.source_browse_url.format(sha=site.lock["sha"], path=path)


def used_in_abi(site: Any, term_label: str, uses: dict[str, FileUsage]) -> tuple[list[str], list[dict[str, Any]]]:
    """MDX lines and TOC entries of the "Used in ABI" section."""
    by_category: dict[str, list[FileUsage]] = defaultdict(list)
    for use in uses.values():
        by_category[use.category].append(use)
    modules = sorted({u.module for u in uses.values()})
    counts = [plural(len(by_category[k]), noun, many) for k, noun, many in (
        ("modules", "ontology module", None), ("processes", "process", "processes"),
        ("queries", "query file", None), ("data", "example dataset", None)) if by_category[k]]
    sha = site.lock["sha"][:7]
    lines = [
        h2(*USED_HEADING),
        "",
        f"{md(upper_first(term_label))} is referenced in {plural(len(uses), 'file')} of "
        f"[jupyter-naas/abi](https://github.com/jupyter-naas/abi/tree/{site.lock['sha']}) (revision `{sha}`): "
        f"{human_list(counts)}, across the {human_list([f'`{m}`' for m in modules])} "
        f"{'module' if len(modules) == 1 else 'modules'}.",
        "",
    ]
    toc = [{"value": USED_HEADING[1], "id": USED_HEADING[0], "level": 2}]
    for key, title in CATEGORIES:
        files = sorted(by_category.get(key, []), key=lambda u: (-u.weight(), u.path))
        if not files:
            continue
        hid = f"used-{key}"
        lines += [h3(hid, title), ""]
        toc.append({"value": title, "id": hid, "level": 3})
        for use in files[:FILES_PER_CATEGORY_MAX]:
            name = Path(use.path).stem
            lines.append(
                f"- [{md(name)}]({source_url(site, use.path)}) (`{use.module}`): {describe_file(site, use)}."
            )
        if len(files) > FILES_PER_CATEGORY_MAX:
            lines.append(f"- And {plural(len(files) - FILES_PER_CATEGORY_MAX, 'more file')}.")
        lines.append("")
    return lines, toc


def used_descendants(builder: Any, iri: Any, usage: dict[str, dict[str, FileUsage]]) -> list[tuple[Any, int]]:
    """Closest subclasses that abi files reference: `[(IRI, file count)]`.
    The search stops at the first used class on each branch."""
    found: dict[Any, int] = {}
    seen = {iri}
    frontier = sorted(builder.named_children.get(iri, ()), key=str)
    while frontier:
        nxt = []
        for child in frontier:
            if child in seen:
                continue
            seen.add(child)
            count = len(usage.get(str(child), {}))
            if count:
                found[child] = count
            else:
                nxt.extend(builder.named_children.get(child, ()))
        frontier = sorted(set(nxt), key=str)
    return sorted(found.items(), key=lambda kv: (-kv[1], str(kv[0])))


def used_through_subclasses(site: Any, term_label: str, used: list[tuple[Any, int]]) -> tuple[list[str], list[dict[str, Any]]]:
    lines = [
        h2(*USED_HEADING),
        "",
        f"No abi `.ttl` file references {md(upper_first(term_label))} directly. "
        f"ABI uses it through {'this subclass' if len(used) == 1 else 'these subclasses'}:",
        "",
    ]
    for iri, count in used[:FILES_PER_CATEGORY_MAX]:
        lines.append(f"- {name_link(site, str(iri))}: referenced in {plural(count, 'file')}.")
    if len(used) > FILES_PER_CATEGORY_MAX:
        lines.append(f"- And {plural(len(used) - FILES_PER_CATEGORY_MAX, 'more subclass', 'more subclasses')}.")
    lines.append("")
    return lines, [{"value": USED_HEADING[1], "id": USED_HEADING[0], "level": 2}]


def guide_section(override: Override) -> tuple[list[str], list[dict[str, Any]]]:
    lines = [
        h2(*GUIDE_HEADING),
        "",
        "{/* Hand-written: " + override.path.relative_to(REPO_ROOT).as_posix() + " */}",
        "",
        override.body.rstrip("\n"),
        "",
    ]
    toc = [{"value": GUIDE_HEADING[1], "id": GUIDE_HEADING[0], "level": 2}]
    toc += [{"value": h, "id": heading_id(h), "level": 3} for h in override_headings(override.body)]
    return lines, toc


def _toc_value(text: str) -> str:
    return re.sub(r"[&<>\"']", lambda m: {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[m.group(0)], text)


def add_sections(page: str, lines: list[str], toc: list[dict[str, Any]]) -> str:
    """Append sections after the template body, add their TOC entries and the
    `Heading` import. Leaves `<OntologyClass ... />` untouched (#9 wires the
    diagram into it)."""
    if not lines:
        return page
    if TOC_LINE not in page:
        raise ValueError("term page has no `export const toc = tocFor(data);` line (template changed?)")
    entries = ", ".join(
        json.dumps({"value": _toc_value(e["value"]), "id": e["id"], "level": e["level"]}, ensure_ascii=False)
        for e in toc
    )
    page = page.replace(TOC_LINE, f"export const toc = [...tocFor(data), {entries}];", 1)
    marker = "import OntologyClass"
    at = page.index(marker)
    page = page[:at] + HEADING_IMPORT + "\n" + page[at:]
    return page.rstrip("\n") + "\n\n" + "\n".join(lines).rstrip("\n") + "\n"


def add_robots(page: str, content: str) -> str:
    if "</head>" not in page:
        raise ValueError("term page has no <head> block (meta.head_mdx, #10)")
    return page.replace("</head>", f'  <meta name="robots" content="{content}" />\n</head>', 1)


# --------------------------------------------------------------------------
# Hooks
# --------------------------------------------------------------------------


@dataclass
class State:
    usage: dict[str, dict[str, FileUsage]]
    overrides: dict[tuple[str, str], Override]
    known: set[str]
    known_urls: set[str]
    used_overrides: set[tuple[str, str]] = field(default_factory=set)
    decisions: dict[str, indexing_rules.Decision] = field(default_factory=dict)
    sections: Counter = field(default_factory=Counter)


def state(builder: Any) -> State:
    found = getattr(builder, STATE_ATTR, None)
    if found is None:
        site = builder.site
        found = State(
            build_usage(site), load_overrides(), {str(i) for i in site.terms}, {t.url for t in site.terms.values()}
        )
        setattr(builder, STATE_ATTR, found)
    return found


def apply(builder: Any, term: Any, data: dict[str, Any], page: str) -> str:
    """Enrich one rendered term page (MDX). Called by `generate.emit`."""
    st = state(builder)
    site = builder.site
    iri = str(term.iri)
    uses = st.usage.get(iri, {})
    override = st.overrides.get((term.ontology.key, term.slug))
    if override is not None:
        problems = validate_override(override, iri, st.known, st.known_urls)
        if problems:
            rel = override.path.relative_to(REPO_ROOT).as_posix()
            raise SystemExit(f"{rel}:\n  - " + "\n  - ".join(problems))
        st.used_overrides.add((term.ontology.key, term.slug))

    decision = indexing_rules.decide(indexing_rules.facts(data, len(uses), override is not None))
    st.decisions[iri] = decision

    lines: list[str] = []
    toc: list[dict[str, Any]] = []
    if uses:
        more, entries = used_in_abi(site, term.label, uses)
        lines += more
        toc += entries
        st.sections["used_in_abi"] += 1
    elif term.kind == "class" and (used := used_descendants(builder, term.iri, st.usage)):
        more, entries = used_through_subclasses(site, term.label, used)
        lines += more
        toc += entries
        st.sections["used_in_abi_via_subclasses"] += 1
    if override is not None:
        more, entries = guide_section(override)
        lines += more
        toc += entries
        st.sections["modeling_guide"] += 1
    page = add_sections(page, lines, toc)
    if not decision.index:
        page = add_robots(page, indexing_rules.NOINDEX)
    return page


def finish(builder: Any, data_dir: Path) -> dict[str, Any]:
    """Check that every override matched a page, print and write the counts."""
    st = state(builder)
    orphans = sorted(set(st.overrides) - st.used_overrides)
    if orphans:
        names = ", ".join(f"content/overrides/{o}/{s}.mdx" for o, s in orphans)
        raise SystemExit(f"enrich: overrides without a page (renamed slug?): {names}")
    by_ontology: dict[str, Counter] = defaultdict(Counter)
    reasons: Counter = Counter()
    for iri, decision in st.decisions.items():
        term = builder.site.terms[_uri(iri)]
        by_ontology[term.ontology.key]["index" if decision.index else "noindex"] += 1
        reasons[decision.reason] += 1
    report = {
        "pages": len(st.decisions),
        "indexed": sum(1 for d in st.decisions.values() if d.index),
        "noindex": sum(1 for d in st.decisions.values() if not d.index),
        "by_ontology": {k: dict(sorted(v.items())) for k, v in sorted(by_ontology.items())},
        "reasons": dict(sorted(reasons.items())),
        "sections": dict(sorted(st.sections.items())),
        "overrides": sorted(f"{o}/{s}" for o, s in st.used_overrides),
    }
    path = data_dir / REPORT_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"enrich: {report['indexed']} indexed, {report['noindex']} noindex, "
        f"'Used in ABI' {st.sections['used_in_abi']} direct + {st.sections['used_in_abi_via_subclasses']} through "
        f"subclasses, {st.sections['modeling_guide']} overrides",
        file=sys.stderr,
    )
    return report


def _uri(iri: str) -> Any:
    from rdflib import URIRef

    return URIRef(iri)
