"""JSON-LD structured data (issue #11, ADR 0001 D2, D3 and D4).

Every URL and `@id` on this origin is the canonical page URL in the D4 form
(`https://ontology.naas.ai/{path}`: absolute, lowercase, no trailing slash),
optionally followed by a `#fragment` that names a node described on that page.

- Term pages (classes and properties) get one `<script type="application/ld+json">`
  in their MDX `<head>` block (`head_mdx`), with an `@graph` of:
  - `WebPage` (the page), whose `mainEntity` is the term and `breadcrumb` the list;
  - `DefinedTerm` (`name`, `description`, `termCode`, `identifier`, `url`,
    `alternateName`, `inDefinedTermSet`, `sameAs`);
  - `DefinedTermSet` of the term's ontology (reference node: name and URL);
  - `BreadcrumbList`: the visible breadcrumb of the page header (#8): the
    ontology landing page, the term's primary-parent chain (D3), then the term.
    Every item links to its own page; ancestors without a page are skipped.
- Site-wide nodes (`WebSite` "Naas Ontology" with its `SearchAction`, and the
  `Organization` Naas, the publisher shared with docs.naas.ai) and the full
  `DefinedTermSet` of each ontology are written to `{data_dir}/_jsonld.json`
  (`write_site_data`). `site/src/components/JsonLd` renders them on every doc
  page, and the term set on its ontology landing page (`/bfo`, `/cco`, ...).

Pure Python, no dependencies. The output is deterministic and compact (no
lists that grow with the ontology: no `hasDefinedTerm`, no children).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Protocol

import meta

CONTEXT = "https://schema.org"
SITE_URL = meta.SITE_URL  # https://ontology.naas.ai
SITE_NAME = meta.SITE_NAME  # Naas Ontology (D2)
SITE_DESCRIPTION = (
    "Classes and properties of BFO, CCO and ABI: definitions, hierarchy and IRIs."
)
LANGUAGE = "en"
HOME_URL = SITE_URL + "/"  # the site root is the only URL with a slash (D4)
WEBSITE_ID = HOME_URL + "#website"
# Same Organization as docs.naas.ai (name "Naas", url https://naas.ai). docs.naas.ai
# gives it no @id; this one is derived from its url, so both describe one node.
ORGANIZATION_ID = "https://naas.ai/#organization"
ORGANIZATION = {"@type": "Organization", "@id": ORGANIZATION_ID, "name": "Naas", "url": "https://naas.ai"}
# Algolia DocSearch search page (@docusaurus/theme-search-algolia, `searchPagePath`).
SEARCH_URL_TEMPLATE = SITE_URL + "/search?q={search_term_string}"
DESCRIPTION_MAX = 1000
SITE_DATA_FILE = "_jsonld.json"


class Ontology(Protocol):
    key: str
    title: str
    name: str


def upper_first(text: str) -> str:
    return text[:1].upper() + text[1:]


def page_url(path: str) -> str:
    """Absolute canonical URL of a site path (D4). Fails on anything else."""
    return meta.canonical_url(path)


def term_set_id(key: str) -> str:
    return page_url(f"/{key}") + "#termset"


# --------------------------------------------------------------------------
# Nodes
# --------------------------------------------------------------------------


def website_node() -> dict[str, Any]:
    return {
        "@type": "WebSite",
        "@id": WEBSITE_ID,
        "name": SITE_NAME,
        "url": HOME_URL,
        "description": SITE_DESCRIPTION,
        "inLanguage": LANGUAGE,
        "publisher": {"@id": ORGANIZATION_ID},
        "potentialAction": {
            "@type": "SearchAction",
            "target": {"@type": "EntryPoint", "urlTemplate": SEARCH_URL_TEMPLATE},
            "query-input": "required name=search_term_string",
        },
    }


def site_graph() -> list[dict[str, Any]]:
    """`WebSite` + `Organization`, rendered once on every page."""
    return [website_node(), dict(ORGANIZATION)]


def term_set_node(onto: Ontology, full: bool = False) -> dict[str, Any]:
    """`DefinedTermSet` of one ontology key. `full` on its landing page; the
    short form (name and URL) is the reference embedded in term pages."""
    node: dict[str, Any] = {
        "@type": "DefinedTermSet",
        "@id": term_set_id(onto.key),
        "name": f"{onto.name} ({onto.title})",
        "url": page_url(f"/{onto.key}"),
    }
    if full:
        node.update(
            {
                "alternateName": onto.title,
                "description": f"Classes and properties of the {onto.name} ({onto.title}): "
                "definitions, hierarchy and IRIs.",
                "inLanguage": LANGUAGE,
                "isPartOf": {"@id": WEBSITE_ID},
                "publisher": {"@id": ORGANIZATION_ID},
            }
        )
    return node


def breadcrumb_items(data: dict[str, Any], onto: Ontology) -> list[tuple[str, str]]:
    """(name, absolute URL) of the visible breadcrumb of a term page."""
    items = [(onto.title, page_url(f"/{onto.key}"))]
    for ref in data.get("breadcrumb") or []:
        if ref.get("url"):  # an ancestor without a page can't be a list item
            items.append((upper_first(ref["label"]), page_url(ref["url"])))
    items.append((upper_first(data["label"]), page_url(data["url"])))
    return items


def breadcrumb_node(data: dict[str, Any], onto: Ontology) -> dict[str, Any]:
    return {
        "@type": "BreadcrumbList",
        "@id": page_url(data["url"]) + "#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": url}
            for i, (name, url) in enumerate(breadcrumb_items(data, onto), start=1)
        ],
    }


def term_node(data: dict[str, Any], onto: Ontology) -> dict[str, Any]:
    url = page_url(data["url"])
    description = data.get("definition") or data.get("description") or ""
    node: dict[str, Any] = {
        "@type": "DefinedTerm",
        "@id": url + "#term",
        "name": upper_first(data["label"]),
        "description": meta.trim(description, DESCRIPTION_MAX) if description else None,
        "termCode": data["id"],
        "identifier": data["iri"],
        "url": url,
        "alternateName": [a for a in data.get("alt_labels") or [] if a] or None,
        "inDefinedTermSet": {"@id": term_set_id(onto.key)},
        "sameAs": data["iri"],
        "mainEntityOfPage": {"@id": url},
    }
    return {k: v for k, v in node.items() if v is not None}


def term_graph(data: dict[str, Any], onto: Ontology) -> dict[str, Any]:
    """The JSON-LD document of a term page."""
    url = page_url(data["url"])
    return {
        "@context": CONTEXT,
        "@graph": [
            {
                "@type": "WebPage",
                "@id": url,
                "url": url,
                "name": upper_first(data["label"]),
                "inLanguage": LANGUAGE,
                "isPartOf": {"@id": WEBSITE_ID},
                "breadcrumb": {"@id": url + "#breadcrumb"},
                "mainEntity": {"@id": url + "#term"},
            },
            term_node(data, onto),
            term_set_node(onto),
            breadcrumb_node(data, onto),
        ],
    }


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------


def to_json(value: Any) -> str:
    """Compact JSON, safe inside a `<script>` element (`<`, `>` and `&` are
    written as `\\u` escapes, which JSON parsers read back unchanged)."""
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def head_mdx(data: dict[str, Any], onto: Ontology) -> list[str]:
    """`<head>` block of a term page with its JSON-LD. A separate block from
    meta.head_mdx (#10): Docusaurus merges every `<head>` of the page."""
    # The script content is a JS string expression, so MDX doesn't parse it.
    script = json.dumps(to_json(term_graph(data, onto)), ensure_ascii=False)
    return [
        "",
        "<head>",
        f"  <script type=\"application/ld+json\">{{{script}}}</script>",
        "</head>",
    ]


def site_data(ontologies: Iterable[Ontology]) -> dict[str, Any]:
    return {
        "site": site_graph(),
        # Keyed by the landing page path, as DocItem sees it (`metadata.permalink`).
        "sets": {f"/{o.key}": term_set_node(o, full=True) for o in ontologies},
    }


def write_site_data(ontologies: Iterable[Ontology], data_dir: Path) -> None:
    """`{data_dir}/_jsonld.json`, read by `site/src/components/JsonLd/Site.js`."""
    path = data_dir / SITE_DATA_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(site_data(ontologies), ensure_ascii=False, indent=2)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
