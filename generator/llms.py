"""LLM-facing outputs: llms.txt, llms-full.txt and one Markdown file per term (#12).

Called by `generate.py` after the pages and JSON are written (`finish(...)`).
It reads the generator's JSON (`site/src/data/ontology/`), never the RDF, and
writes plain static files into `site/static/`, which Docusaurus copies to the
build output untouched (nothing is imported by webpack):

- `llms.txt`: short index in the https://llmstxt.org format (H1, blockquote,
  sections of `- [name](url): notes`), like https://docs.naas.ai/llms.txt;
- `llms-full.txt`: every term in one file (the same text as the per-term files);
- `/{ontology}/{slug}.md`: the Markdown version of each class and property
  page. Drop `.md` for the HTML page.

URLs follow ADR 0001 D4: absolute `https://ontology.naas.ai/...`, lowercase,
no trailing slash. The site root is the only one with a slash.

All outputs are build output (git-ignored) and deterministic for a given
`abi.lock`.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_ORIGIN = "https://ontology.naas.ai"
DOCS_DIR = REPO_ROOT / "site" / "docs"
STATIC_DIR = REPO_ROOT / "site" / "static"

SITE_NAME = "Naas Ontology"
SUMMARY = (
    "Naas Ontology is the open reference for the ontologies behind ABI (Agentic Brain Infrastructure): "
    "BFO (ISO 21838-2), the Common Core Ontologies (CCO), the ABI extensions for AI agents, "
    "and application-level ontologies for third-party tools. Every class and property has its own page."
)

# Display name and one-line description per ontology key (ADR 0001 D3), in listing order.
ONTOLOGIES = {
    "bfo": ("BFO", "Basic Formal Ontology: the top-level classes and relations (ISO 21838-2)."),
    "cco": ("CCO", "Common Core Ontologies: mid-level classes common to many domains."),
    "abi": ("ABI", "ABI extensions: domain classes for AI agents, systems and workflows."),
    "applications": ("Applications", "Application-level ontologies for third-party systems and tools."),
}
# Hand-written sections of site/docs, in listing order: directory -> heading.
GUIDE_DIRS = {
    "ontology-essentials": "Ontology essentials",
    "design-patterns": "Design patterns",
    "guides": "Guides",
    "reference": "Reference",
}


def page_url(path: str) -> str:
    """Canonical HTML URL for a site path such as `/cco/x` (D4)."""
    return SITE_ORIGIN + (path if path != "/" else "/")


def md_url(path: str) -> str:
    return f"{SITE_ORIGIN}{path}.md"


def inline(text: str) -> str:
    """Collapse whitespace so a value fits on one list line."""
    return re.sub(r"\s+", " ", text).strip()


def upper_first(text: str) -> str:
    return text[:1].upper() + text[1:]


def ref_text(ref: dict[str, Any]) -> str:
    """Markdown for a Ref: a link to the term's .md when it has a page, else its label and IRI."""
    label = inline(ref["label"])
    if ref.get("url"):
        return f"[{label}]({md_url(ref['url'])})"
    if ref["iri"].startswith("http://www.w3.org/"):  # xsd:string, owl:Thing, ...
        return label
    return f"{label} (<{ref['iri']}>)"


def expr_text(e: dict[str, Any], nested: bool = False) -> str:
    """Manchester-like rendering of an OWL expression (same shape as generate.Site.render)."""
    kind = e["type"]
    if kind == "ref":
        return ref_text(e)
    if kind == "literal":
        return f"`{e['value']}`"
    if kind in ("or", "and"):
        text = f" {kind} ".join(expr_text(o, True) for o in e["operands"])
        return f"({text})" if nested and len(e["operands"]) > 1 else text
    if kind == "not":
        return f"not {expr_text(e['operand'], True)}"
    if kind == "one_of":
        return "one of (" + ", ".join(expr_text(m, True) for m in e["members"]) + ")"
    if kind == "inverse":
        return f"inverse {expr_text(e['property'], True)}"
    if kind in ("some", "only", "value"):
        text = f"{expr_text(e['property'], True)} {kind} {expr_text(e['filler'], True)}"
        return f"({text})" if nested else text
    if kind == "self":
        return f"{expr_text(e['property'], True)} Self"
    if kind in ("min", "max", "exactly"):
        text = f"{expr_text(e['property'], True)} {kind} {e['cardinality']}"
        if "filler" in e:
            text += f" {expr_text(e['filler'], True)}"
        return f"({text})" if nested else text
    if kind == "datatype_restriction":
        facets = ", ".join(f"{f['facet'].rsplit('#', 1)[-1]} {f['value']}" for f in e["facets"])
        return f"{expr_text(e['datatype'], True)}[{facets}]"
    return "(unsupported expression)"


def term_markdown(data: dict[str, Any], lock: dict[str, str]) -> str:
    """The Markdown version of one class or property page."""
    kind_word = "class" if data["kind"] == "class" else f"{data['property_type']} property"
    lines = [f"# {upper_first(inline(data['label']))}", ""]
    if data["definition"]:
        lines += [f"> {inline(data['definition'])}", ""]
    lines += [
        f"- Type: {kind_word} of {data['ontology_title']}",
        f"- IRI: {data['iri']}",
        f"- Page: {page_url(data['url'])}",
    ]
    if data["alt_labels"]:
        lines.append(f"- Also known as: {', '.join(inline(a) for a in data['alt_labels'])}")
    if data["deprecated"]:
        lines.append("- Deprecated: yes")
    lines.append("")

    def section(heading: str, items: list[str]) -> None:
        if items:
            lines.extend([f"## {heading}", "", *items, ""])

    def refs(items: list[dict[str, Any]]) -> list[str]:
        return [f"- {ref_text(r)}" for r in items]

    section("Examples", [f"- {inline(e)}" for e in data["examples"]])
    if data["kind"] == "class":
        section("Parent classes", refs(data["parents"]))
        section("Subclasses", refs(data["children"]))
        section("Equivalent to", [f"- {expr_text(e)}" for e in data["equivalent_to"]])
        section("Relations", [f"- {expr_text(e)}" for e in data["restrictions"]])
        section("Disjoint with", refs(data["disjoint_with"]))
        props = []
        inherited: dict[str, list[str]] = {}
        owners: dict[str, dict[str, Any]] = {}
        for r in data["properties"]:
            if r["inherited_from"] is None:
                rng = "; ".join(expr_text(e) for e in r["range"]) or "-"
                props.append(f"- {ref_text(r['property'])}: {r['property_type']}, range {rng}")
            else:  # inherited properties are listed by name only, to keep llms-full.txt small
                iri = r["inherited_from"]["iri"]
                owners[iri] = r["inherited_from"]
                inherited.setdefault(iri, []).append(ref_text(r["property"]))
        for iri in sorted(owners, key=lambda i: owners[i]["label"].lower()):
            props.append(f"- Inherited from {ref_text(owners[iri])}: {', '.join(inherited[iri])}")
        section("Properties", props)
        section("Range of", refs(data["range_of"]))
    else:
        section("Domain", [f"- {expr_text(e)}" for e in data["domain"]])
        section("Range", [f"- {expr_text(e)}" for e in data["range"]])
        section("Inverse of", refs(data["inverse_of"]))
        section("Parent properties", refs(data["parents"]))
        section("Subproperties", refs(data["children"]))
        section("Characteristics", [f"- {c}" for c in data["characteristics"]])
    section("Scope notes", [f"- {inline(n)}" for n in data["scope_notes"]])
    section("Comments", [f"- {inline(c)}" for c in data["comments"]])
    section("Definition source", [f"- {s}" for s in data["definition_sources"]])
    src = data["source"]
    section("Source", [f"Declared in {src['url']} (abi `{src['ref'] or src['sha'][:12]}`, `{src['sha'][:12]}`)."])
    return "\n".join(lines).rstrip() + "\n"


def front_matter(path: Path) -> dict[str, str]:
    """Flat `key: value` pairs of a Markdown file's front matter (enough for title, description, slug)."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    out: dict[str, str] = {}
    for line in (m.group(1).splitlines() if m else []):
        k, sep, v = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            out[k.strip()] = v.strip().strip("\"'")
    return out


def guide_entries(docs_dir: Path) -> dict[str, list[tuple[str, str, str]]]:
    """Hand-written pages per GUIDE_DIRS: (title, absolute URL, description). Order: sidebar_position, then title."""
    out: dict[str, list[tuple[str, str, str]]] = {}
    for directory in GUIDE_DIRS:
        rows = []
        for f in sorted((docs_dir / directory).glob("*.md*")):
            if f.name.startswith("_") or f.stem == "index":
                continue
            fm = front_matter(f)
            path = fm.get("slug") or f"/{directory}/{f.stem}"
            rows.append((int(fm.get("sidebar_position", "999")), fm.get("title") or upper_first(f.stem.replace("-", " ")), page_url(path), fm.get("description", "")))
        out[directory] = [(t, u, d) for _, t, u, d in sorted(rows)]
    return out


def llms_txt(index: dict[str, Any], terms: dict[str, dict[str, Any]], lock: dict[str, str], docs_dir: Path) -> str:
    lines = [f"# {SITE_NAME}", "", f"> {SUMMARY}", ""]
    lines += [
        f"The reference pages are generated from the .ttl files of https://github.com/jupyter-naas/abi "
        f"at `{lock['ref'] or lock['sha'][:12]}` (commit `{lock['sha'][:12]}`, {lock['date'][:10]}).",
        "",
        "Links to term pages below are raw Markdown. Drop `.md` for the HTML page. "
        f"Every term in one file: {SITE_ORIGIN}/llms-full.txt. Full URL list: {SITE_ORIGIN}/sitemap.xml",
        "",
    ]
    guides = guide_entries(docs_dir)
    for directory, heading in GUIDE_DIRS.items():
        if guides[directory]:
            lines += [f"## {heading}", ""]
            for title, url, desc in guides[directory]:
                lines.append(f"- [{title}]({url})" + (f": {desc}" if desc else ""))
            lines.append("")
    for key, (name, blurb) in ONTOLOGIES.items():
        members = [t for t in terms.values() if t["ontology"] == key]
        classes = sum(1 for t in members if t["kind"] == "class")
        lines += [
            f"## {name}",
            "",
            f"- [{name} overview]({page_url('/' + key)}): {blurb} {classes} classes, {len(members) - classes} properties.",
        ]
        # Entry points: all classes of BFO; elsewhere the 15 largest classes whose parent is outside
        # the ontology. Every other term is in llms-full.txt and reachable from these pages.
        roots = sorted(
            (
                t for t in terms.values()
                if t["ontology"] == key and t["kind"] == "class"
                and (key == "bfo" or not ((index[t["url"]]["primary_parent"] or {}).get("url") or "").startswith(f"/{key}/"))
            ),
            key=lambda t: (-len(index[t["url"]]["children"]), t["label"].lower(), t["slug"]),
        )
        if key != "bfo":
            roots = roots[:15]
        for t in sorted(roots, key=lambda t: (t["label"].lower(), t["slug"])):
            d = inline(index[t["url"]]["description"])
            if len(d) > 160:
                d = d[:159].rsplit(" ", 1)[0] + "\u2026"
            lines.append(f"- [{upper_first(inline(t['label']))}]({md_url(t['url'])})" + (f": {d}" if d else ""))
        lines.append("")
    lines += [
        "## Optional",
        "",
        f"- [Full text of every term]({SITE_ORIGIN}/llms-full.txt): all classes and properties in one Markdown file",
        f"- [Sitemap]({SITE_ORIGIN}/sitemap.xml): every HTML page",
        "- [Source ontologies](https://github.com/jupyter-naas/abi): the .ttl files in jupyter-naas/abi",
        "",
    ]
    return "\n".join(lines)


def finish(
    data_dir: Path,
    lock: dict[str, str],
    keys: list[str],
    out_dir: Path = STATIC_DIR,
    docs_dir: Path = DOCS_DIR,
) -> dict[str, int]:
    """Write llms.txt, llms-full.txt and the per-term .md files. Returns counts."""
    terms: dict[str, dict[str, Any]] = json.loads((data_dir / "terms.json").read_text(encoding="utf-8"))
    ordered = sorted(terms.values(), key=lambda t: (keys.index(t["ontology"]) if t["ontology"] in keys else 99, t["url"]))

    for key in keys:  # drop the previous run's files
        shutil.rmtree(out_dir / key, ignore_errors=True)
    for name in ("llms.txt", "llms-full.txt"):
        (out_dir / name).unlink(missing_ok=True)

    index: dict[str, Any] = {}
    full = [f"# {SITE_NAME}: full text", "", f"> {SUMMARY}", ""]
    for t in ordered:
        data = json.loads((data_dir / t["ontology"] / f"{t['slug']}.json").read_text(encoding="utf-8"))
        index[t["url"]] = data
        text = term_markdown(data, lock)
        target = out_dir / f"{t['url'].lstrip('/')}.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        full += [text, "---", ""]

    (out_dir / "llms-full.txt").write_text("\n".join(full), encoding="utf-8", newline="\n")
    (out_dir / "llms.txt").write_text(llms_txt(index, terms, lock, docs_dir), encoding="utf-8", newline="\n")
    return {"terms": len(ordered)}
