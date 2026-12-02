"""Slugs for ontology term pages (ADR 0001, D5).

Pure Python, no rdflib, so it can be imported and tested on its own.

Public API:

- `pick_label(rdfs_labels, skos_pref_labels, iri)`: the label used for a term.
- `split_local_name(iri)`: the camelCase/underscore-split local name of an IRI.
- `slugify(text)`: steps 1-6 of the slug function (may return "").
- `base_slug(label, iri)`: steps 1-7, never empty.
- `assign_slugs(terms)`: unique slug per term inside each ontology key,
  applying the collision suffixes (kind, then module, then hash).

Not implemented here on purpose (issue #6 adds them): the committed lockfile
`generator/slugs.lock.json`, label-change redirects and removed terms.
`assign_slugs` is deterministic for a given set of terms: the result does not
depend on the order of the input.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable, Sequence

MAX_SLUG_LENGTH = 80
RESERVED_SLUGS = frozenset({"index"})
KINDS = ("class", "property", "individual")

# (value, language tag or None)
LangValue = tuple[str, "str | None"]


@dataclass(frozen=True)
class SlugTerm:
    """What `assign_slugs` needs to know about a term."""

    iri: str
    ontology: str
    label: str
    kind: str  # one of KINDS
    module: str = ""  # module key, used as a suffix in the `applications` ontology


def short_hash(iri: str) -> str:
    """First 6 hex digits of sha256(IRI)."""
    return hashlib.sha256(iri.encode("utf-8")).hexdigest()[:6]


def local_name(iri: str) -> str:
    """The part of the IRI after the last `#` or `/`."""
    return re.split(r"[#/]", iri.rstrip("#/"))[-1]


def split_local_name(iri: str) -> str:
    """Local name split at camelCase boundaries and at `_`.

    `AIAgent` -> `AI Agent`, `hasBackingDataSource` -> `has Backing Data Source`.
    """
    name = local_name(iri).replace("_", " ")
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", name)
    return re.sub(r"\s+", " ", name).strip()


def _pick(values: Sequence[LangValue]) -> str | None:
    for wanted in ("en", None):
        candidates = [
            unicodedata.normalize("NFC", value).strip()
            for value, lang in values
            if (lang.lower() if lang else None) == wanted
        ]
        candidates = [c for c in candidates if c]
        if candidates:
            return min(candidates)
    return None


def pick_label(
    rdfs_labels: Sequence[LangValue],
    skos_pref_labels: Sequence[LangValue],
    iri: str,
) -> str:
    """Label per D5: rdfs:label (en, then untagged), then skos:prefLabel, then
    the split local name. Several candidates: the smallest after NFC."""
    return _pick(rdfs_labels) or _pick(skos_pref_labels) or split_local_name(iri)


def slugify(text: str) -> str:
    """Steps 1-6 of D5. Returns "" when nothing is left."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.replace("'", "").replace("’", "")
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    if len(text) > MAX_SLUG_LENGTH:
        cut = text.rfind("-", 0, MAX_SLUG_LENGTH + 1)
        text = text[:cut] if cut > 0 else text[:MAX_SLUG_LENGTH]
        text = text.strip("-")
    return text


def base_slug(label: str, iri: str) -> str:
    """Steps 1-7 of D5: never empty. Step 8 (reserved slugs) is handled by
    `assign_slugs`."""
    return slugify(label) or slugify(split_local_name(iri)) or f"term-{short_hash(iri)}"


def _suffix_candidates(group: list[SlugTerm], base: str, ontology: str) -> list[dict[str, str]]:
    candidates = []
    if len({t.kind for t in group}) > 1:
        candidates.append({t.iri: f"{base}-{t.kind}" for t in group})
    if ontology == "applications":
        candidates.append({t.iri: f"{base}-{slugify(t.module) or 'module'}" for t in group})
    candidates.append({t.iri: f"{base}-{short_hash(t.iri)}" for t in group})
    return candidates


def assign_slugs(terms: Iterable[SlugTerm]) -> dict[str, str]:
    """Map every term IRI to a slug that is unique inside its ontology key.

    Terms sharing a base slug (or getting a reserved one) form a collision
    group. All members of a group get the first suffix that makes every slug
    unique in the ontology: `-{kind}` if the kinds differ, `-{module}` (only
    in `applications`), then `-{h6}`.
    """
    terms = sorted(set(terms), key=lambda t: t.iri)
    seen_iris: set[str] = set()
    for term in terms:
        if term.iri in seen_iris:
            raise ValueError(f"term declared twice with different data: {term.iri}")
        seen_iris.add(term.iri)
        if term.kind not in KINDS:
            raise ValueError(f"unknown kind {term.kind!r} for {term.iri}")

    result: dict[str, str] = {}
    by_ontology: dict[str, list[SlugTerm]] = defaultdict(list)
    for term in terms:
        by_ontology[term.ontology].append(term)

    for ontology in sorted(by_ontology):
        groups: dict[str, list[SlugTerm]] = defaultdict(list)
        for term in by_ontology[ontology]:
            groups[base_slug(term.label, term.iri)].append(term)

        taken: set[str] = set()
        colliding: list[tuple[str, list[SlugTerm]]] = []
        for base in sorted(groups):
            group = groups[base]
            if len(group) == 1 and base not in RESERVED_SLUGS:
                result[group[0].iri] = base
                taken.add(base)
            else:
                colliding.append((base, group))

        for base, group in colliding:
            for candidate in _suffix_candidates(group, base, ontology):
                slugs = list(candidate.values())
                if len(set(slugs)) == len(slugs) and not taken.intersection(slugs):
                    result.update(candidate)
                    taken.update(slugs)
                    break
            else:
                raise ValueError(f"cannot disambiguate slug {base!r} in {ontology!r}")
    return result
