"""Page metadata for the generated term pages (issue #10, ADR 0001 D2 and D4).

Owns the rules for `<title>`, meta description, keywords, canonical URL and
the Open Graph / Twitter tags that differ per term page. Site-wide tags
(`og:site_name`, `twitter:site`, `og:image`, ...) live in `site/config/seo.js`.

- Title: `{Label} ({ONTOLOGY}) | Naas Ontology` (D2). When two pages would get
  the same title, the part in parentheses is qualified, in this order, until
  the titles differ: kind (`class`, `object property`, ...), module, local id,
  then a 6-hex-digit hash of the IRI.
- Description: the definition, trimmed to 155 characters at a word boundary.
  Short definitions are completed with the term's context (kind, ontology,
  parent). Without a definition: label, kind, ontology and parent. When two
  pages would get the same description, each gets a `{Label} ({ONTOLOGY} ...):`
  prefix, qualified like the title, so every description is unique.
- Keywords: label, alternative labels, IRI and local id.
- Canonical URL and `og:url`: `https://ontology.naas.ai/{ontology}/{slug}`
  (D4: absolute, lowercase, no trailing slash).

Pure Python, no dependencies: `assign_meta` only needs plain term records.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Iterable

SITE_NAME = "Naas Ontology"
SITE_URL = "https://ontology.naas.ai"
TITLE_SUFFIX = f" | {SITE_NAME}"
DESCRIPTION_MAX = 155
# Definitions shorter than this get the term's context appended.
DESCRIPTION_SHORT = 110
ELLIPSIS = "\u2026"
_D4_PATH = re.compile(r"/(?:[a-z0-9-]+(?:/[a-z0-9-]+)*)?")


@dataclass
class TermRecord:
    """What the metadata rules need to know about one term page."""

    iri: str
    id: str  # IRI local name, e.g. ont00000958
    url: str  # site path, e.g. /cco/information-content-entity
    kind: str  # "class" | "property"
    property_type: str | None  # "object" | "datatype" | "annotation"
    label: str
    ontology_title: str  # e.g. CCO
    ontology_name: str  # e.g. Common Core Ontologies
    module: str
    definition: str | None = None
    parent_label: str | None = None
    alt_labels: list[str] = field(default_factory=list)


@dataclass
class PageMeta:
    title: str  # full <title>, suffix included
    description: str
    keywords: list[str]
    canonical: str
    og_type: str


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(text))).strip()


def upper_first(text: str) -> str:
    return text[:1].upper() + text[1:]


def trim(text: str, limit: int = DESCRIPTION_MAX) -> str:
    """Cut at the last word boundary before `limit`, with an ellipsis."""
    text = clean(text)
    if len(text) <= limit:
        return text
    cut = text.rfind(" ", 0, limit)
    cut = cut if cut > limit // 2 else limit - 1
    return text[:cut].rstrip(" ,;:.-") + "…"


def kind_word(record: TermRecord) -> str:
    if record.kind == "class":
        return "class"
    return f"{record.property_type} property" if record.property_type else "property"


def article(word: str) -> str:
    return "an" if word[:1].lower() in "aeiou" else "a"


def canonical_url(path: str) -> str:
    """Absolute URL in the ADR D4 form. Fails on anything else."""
    if not _D4_PATH.fullmatch(path) or (path.endswith("/") and path != "/"):
        raise ValueError(f"URL path {path!r} is not in the ADR 0001 D4 form")
    return SITE_URL + path


# --------------------------------------------------------------------------
# Single-page rules
# --------------------------------------------------------------------------


def context_sentence(record: TermRecord, with_parent: bool = True) -> str:
    """`{Kind} of the {Ontology} ({TITLE}), subclass of {Parent}.`"""
    kind = upper_first(kind_word(record))
    text = f"{kind} of the {record.ontology_name} ({record.ontology_title})"
    if with_parent and record.parent_label:
        relation = "subclass" if record.kind == "class" else "subproperty"
        text += f", {relation} of {record.parent_label}"
    return text + "."


def base_description(record: TermRecord) -> str:
    label = upper_first(clean(record.label))
    if record.definition and clean(record.definition):
        text = trim(record.definition)
        if len(text) < DESCRIPTION_SHORT:
            stem = text if text.endswith((".", "!", "?", ELLIPSIS)) else text + "."
            for extra in (context_sentence(record), context_sentence(record, with_parent=False)):
                if len(stem) + 1 + len(extra) <= DESCRIPTION_MAX:
                    return f"{stem} {extra}"
        return text
    kind = kind_word(record)
    text = f"{label} is {article(kind)} {kind} of the {record.ontology_name} ({record.ontology_title})"
    if record.parent_label:
        relation = "subclass" if record.kind == "class" else "subproperty"
        text += f", {relation} of {record.parent_label}"
    text += ". Definition, hierarchy, properties and IRI."
    return trim(text)


def keywords(record: TermRecord) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for value in [record.label, *record.alt_labels, record.iri, record.id]:
        value = clean(value) if value else ""
        if value and value.casefold() not in seen:
            seen.add(value.casefold())
            out.append(value)
    return out


def qualifiers(record: TermRecord, level: int) -> list[str]:
    """Parenthesised qualifiers used to tell pages apart, by level."""
    parts = [record.ontology_title]
    if level >= 1:
        parts.append(kind_word(record))
    if level >= 2:
        parts.append(record.module)
    if level >= 3:
        parts.append(record.id)
    if level >= 4:  # IRIs are unique, so this level always is
        parts.append(hashlib.sha256(record.iri.encode("utf-8")).hexdigest()[:6])
    return parts


def page_title(record: TermRecord, level: int = 0) -> str:
    return f"{upper_first(clean(record.label))} ({', '.join(qualifiers(record, level))})"


def prefixed_description(record: TermRecord, level: int) -> str:
    """Description with a `{Label} ({ONTOLOGY}, ...):` prefix (dedupe)."""
    prefix = f"{page_title(record, level)}: "
    body = trim(record.definition) if record.definition and clean(record.definition) else base_description(record)
    return trim(prefix + body)


# --------------------------------------------------------------------------
# Site-wide assignment (uniqueness)
# --------------------------------------------------------------------------

MAX_LEVEL = 4


def _unique(records: list[TermRecord], render, start: int) -> dict[str, str]:
    """Render each record at the lowest level >= `start` that is unique among
    the records sharing its value at the previous level."""
    out: dict[str, str] = {}
    pending = {r.iri: r for r in records}
    level = start
    while pending:
        values = {iri: render(r, level) for iri, r in pending.items()}
        counts: dict[str, int] = {}
        taken = {v.casefold() for v in out.values()}
        for value in values.values():
            counts[value.casefold()] = counts.get(value.casefold(), 0) + 1
        for iri in sorted(values):
            key = values[iri].casefold()
            if (counts[key] == 1 and key not in taken) or level >= MAX_LEVEL:
                out[iri] = values[iri]
                del pending[iri]
        level += 1
    return out


def assign_meta(records: Iterable[TermRecord]) -> dict[str, PageMeta]:
    """Metadata for every term page, keyed by IRI. Titles and descriptions
    are unique across the given records (compared case-insensitively)."""
    records = sorted(records, key=lambda r: r.iri)

    # Titles: group by the plain title, qualify colliding groups.
    titles: dict[str, str] = {}
    groups: dict[str, list[TermRecord]] = {}
    for r in records:
        groups.setdefault(page_title(r).casefold(), []).append(r)
    for group in groups.values():
        if len(group) == 1:
            titles[group[0].iri] = page_title(group[0])
        else:
            titles.update(_unique(group, page_title, 1))

    # Descriptions: plain where unique, prefixed where shared.
    descriptions: dict[str, str] = {}
    dgroups: dict[str, list[TermRecord]] = {}
    for r in records:
        dgroups.setdefault(base_description(r).casefold(), []).append(r)
    for group in dgroups.values():
        if len(group) == 1:
            descriptions[group[0].iri] = base_description(group[0])
        else:
            descriptions.update(_unique(group, prefixed_description, 0))
    # A prefixed description could equal another page's plain one: re-qualify.
    seen: dict[str, str] = {}
    for iri in sorted(descriptions):
        key = descriptions[iri].casefold()
        if key in seen:
            r = next(x for x in records if x.iri == iri)
            descriptions[iri] = prefixed_description(r, MAX_LEVEL)
            key = descriptions[iri].casefold()
        seen[key] = iri

    return {
        r.iri: PageMeta(
            title=titles[r.iri] + TITLE_SUFFIX,
            description=descriptions[r.iri],
            keywords=keywords(r),
            canonical=canonical_url(r.url),
            og_type="article",
        )
        for r in records
    }


def uniqueness_stats(metas: dict[str, PageMeta]) -> dict[str, int]:
    titles = [m.title.casefold() for m in metas.values()]
    descriptions = [m.description.casefold() for m in metas.values()]
    return {
        "pages": len(metas),
        "duplicate_titles": len(titles) - len(set(titles)),
        "duplicate_descriptions": len(descriptions) - len(set(descriptions)),
        "empty_descriptions": sum(1 for d in descriptions if not d.strip()),
    }


# --------------------------------------------------------------------------
# MDX output
# --------------------------------------------------------------------------


def _js(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def head_mdx(meta: PageMeta) -> list[str]:
    """`<head>` block for an MDX page. It overrides the tags Docusaurus derives
    from the front matter `title` (the H1, without the ontology) and sets the
    term-page Open Graph type. Docusaurus' Helmet keeps the last value per
    `<title>`, `<link rel="canonical">` and meta `name`/`property`."""
    return [
        "<head>",
        f"  <title>{{{_js(meta.title)}}}</title>",
        f"  <meta property=\"og:title\" content={{{_js(meta.title)}}} />",
        f"  <meta property=\"og:type\" content={{{_js(meta.og_type)}}} />",
        f"  <link rel=\"canonical\" href={{{_js(meta.canonical)}}} />",
        f"  <meta property=\"og:url\" content={{{_js(meta.canonical)}}} />",
        "</head>",
    ]
