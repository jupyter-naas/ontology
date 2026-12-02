"""Slugs for ontology term pages (ADR 0001, D5).

Pure Python, no rdflib, so it can be imported and tested on its own.

Public API:

- `pick_label(rdfs_labels, skos_pref_labels, iri)`: the label used for a term.
- `split_local_name(iri)`: the camelCase/underscore-split local name of an IRI.
- `slugify(text)`: steps 1-6 of the slug function (may return "").
- `base_slug(label, iri)`: steps 1-7, never empty.
- `assign_slugs(terms, lock=None)`: unique slug per term inside each ontology
  key, applying the collision suffixes (kind, then module, then hash). With a
  slug lock, published slugs never move (see below).
- `read_lock(path)`, `update_lock(lock, terms, slugs, parents)`,
  `write_lock(path, lock)`: the committed lockfile `generator/slugs.lock.json`.

Slug lock (`generator/slugs.lock.json`, D5): IRI -> entry, sorted by IRI.

    {
      "<iri>": {
        "ontology": "cco",                     # ontology key of the page
        "slug": "information-content-entity",  # current slug
        "label": "Information Content Entity", # label the slug was made from
        "parent": "<iri>" | null,              # primary parent (Q4 fallback)
        "previous": ["/cco/old-slug"],         # earlier URL paths, redirected (D6)
        "removed": true                        # only when the term left abi
      }
    }

- A locked term keeps its slug unless its label changed in a way that changes
  its base slug, or it moved to another ontology key. Then it gets a new slug
  and its old path is appended to `previous`.
- Every slug ever published in an ontology (current, previous, removed) stays
  reserved for its term: new terms colliding with it get a suffix.
- A term missing from abi stays in the lock with `"removed": true`.

`assign_slugs` is deterministic for a given (set of terms, lock): the result
does not depend on the order of the input. With an empty lock it gives the
same result as without one.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

MAX_SLUG_LENGTH = 80
RESERVED_SLUGS = frozenset({"index"})
KINDS = ("class", "property", "individual")

# (value, language tag or None)
LangValue = tuple[str, "str | None"]
# IRI -> lock entry (see the module docstring)
Lock = dict[str, dict[str, Any]]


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


def _suffix_candidates(
    group: list[SlugTerm], base: str, ontology: str, holder_kinds: set[str]
) -> list[dict[str, str]]:
    candidates = []
    if len({t.kind for t in group} | holder_kinds) > 1:
        candidates.append({t.iri: f"{base}-{t.kind}" for t in group})
    if ontology == "applications":
        candidates.append({t.iri: f"{base}-{slugify(t.module) or 'module'}" for t in group})
    candidates.append({t.iri: f"{base}-{short_hash(t.iri)}" for t in group})
    return candidates


def _path_slug(path: str, ontology: str) -> str | None:
    prefix = f"/{ontology}/"
    return path[len(prefix):] if path.startswith(prefix) else None


def _keeps_locked_slug(term: SlugTerm, entry: Mapping[str, Any] | None) -> bool:
    if not entry or entry.get("ontology") != term.ontology or not entry.get("slug"):
        return False
    old_label = entry.get("label")
    return old_label is None or base_slug(old_label, term.iri) == base_slug(term.label, term.iri)


def assign_slugs(terms: Iterable[SlugTerm], lock: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, str]:
    """Map every term IRI to a slug that is unique inside its ontology key.

    Terms in `lock` keep their locked slug (unless their base slug or their
    ontology changed). The other terms sharing a base slug with each other or
    with a reserved slug (`index`, or any slug published in the lock) form a
    collision group. All new members of a group get the first suffix that
    makes every slug unique in the ontology: `-{kind}` if the kinds in the
    group differ, `-{module}` (only in `applications`), then `-{h6}`.
    """
    lock = lock or {}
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
    current = {t.iri: t for t in terms}

    for ontology in sorted(by_ontology):
        # slug -> IRI of the term it was published for (current, previous or removed)
        owner: dict[str, str] = {}
        for iri in sorted(lock):
            entry = lock[iri]
            if entry.get("ontology") == ontology and entry.get("slug"):
                owner.setdefault(entry["slug"], iri)
            for path in entry.get("previous", []):
                slug = _path_slug(path, ontology)
                if slug:
                    owner.setdefault(slug, iri)

        holder_kinds: dict[str, set[str]] = defaultdict(set)
        fresh: list[SlugTerm] = []
        for term in by_ontology[ontology]:
            entry = lock.get(term.iri)
            if _keeps_locked_slug(term, entry):
                result[term.iri] = entry["slug"]  # type: ignore[index]
                owner[entry["slug"]] = term.iri  # type: ignore[index]
                holder_kinds[entry["slug"]].add(term.kind)  # type: ignore[index]
            else:
                fresh.append(term)

        def free(slug: str, iri: str) -> bool:
            return owner.get(slug, iri) == iri

        groups: dict[str, list[SlugTerm]] = defaultdict(list)
        for term in fresh:
            groups[base_slug(term.label, term.iri)].append(term)

        colliding: list[tuple[str, list[SlugTerm]]] = []
        for base in sorted(groups):
            group = groups[base]
            if len(group) == 1 and base not in RESERVED_SLUGS and free(base, group[0].iri):
                result[group[0].iri] = base
                owner[base] = group[0].iri
            else:
                colliding.append((base, group))

        for base, group in colliding:
            holder = owner.get(base)
            kinds = holder_kinds.get(base, set()) | (
                {current[holder].kind} if holder in current and holder not in {t.iri for t in group} else set()
            )
            for candidate in _suffix_candidates(group, base, ontology, kinds):
                slugs = list(candidate.values())
                if len(set(slugs)) == len(slugs) and all(free(s, i) for i, s in candidate.items()):
                    result.update(candidate)
                    owner.update({s: i for i, s in candidate.items()})
                    break
            else:
                raise ValueError(f"cannot disambiguate slug {base!r} in {ontology!r}")
    return result


# --------------------------------------------------------------------------
# Lockfile
# --------------------------------------------------------------------------


def read_lock(path: Path) -> Lock:
    """The lock at `path`, or an empty lock if the file doesn't exist."""
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return data


def update_lock(
    lock: Mapping[str, Mapping[str, Any]],
    terms: Iterable[SlugTerm],
    slugs: Mapping[str, str],
    parents: Mapping[str, str | None],
) -> Lock:
    """The next lock: current terms with their slugs, earlier paths in
    `previous`, and terms missing from `terms` kept with `"removed": true`."""
    new: Lock = {}
    for term in sorted(set(terms), key=lambda t: t.iri):
        old = lock.get(term.iri) or {}
        path = f"/{term.ontology}/{slugs[term.iri]}"
        previous = [p for p in old.get("previous", []) if p != path]
        if old.get("ontology") and old.get("slug"):
            old_path = f"/{old['ontology']}/{old['slug']}"
            if old_path != path and old_path not in previous:
                previous.append(old_path)
        new[term.iri] = {
            "ontology": term.ontology,
            "slug": slugs[term.iri],
            "label": term.label,
            "parent": parents.get(term.iri),
            "previous": previous,
        }
    for iri, old in lock.items():
        if iri not in new:
            new[iri] = {**old, "removed": True}
    return dict(sorted(new.items()))


def write_lock(path: Path, lock: Mapping[str, Any]) -> None:
    """One entry per line, sorted by IRI, so diffs show one line per term."""
    lines = [
        f"  {json.dumps(iri, ensure_ascii=False)}: {json.dumps(lock[iri], ensure_ascii=False)}"
        for iri in sorted(lock)
    ]
    text = "{\n" + ",\n".join(lines) + "\n}\n" if lines else "{}\n"
    path.write_text(text, encoding="utf-8", newline="\n")
