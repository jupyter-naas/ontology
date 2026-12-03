"""docs.naas.ai links on term pages (issue #16).

The links are kept in `site/src/components/RelatedDocs/mapping.json`, shared
with the `<RelatedDocs>` React component of the hand-written pages:

- `docs`: docs.naas.ai pages by id (`{title, href, description}`);
- `pages`: hand-written page permalink -> doc ids;
- `terms`: term IRI -> doc ids.

`wire(page, iri)` is called by `generate.py` on every term page, after the
other hooks. For a term listed under `terms`, it adds the resolved list as an
`export const relatedDocs` and passes it to the class template (#8), which
shows it under "Related > On docs.naas.ai" and in the table of contents:

    export const relatedDocs = [{"title": ..., "href": ..., "description": ...}];

    export const toc = tocFor(data, {relatedDocs});

    <OntologyClass data={data} relatedDocs={relatedDocs} ... />

Other pages are returned unchanged.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

MAPPING = Path(__file__).resolve().parent.parent / "site" / "src" / "components" / "RelatedDocs" / "mapping.json"
TOC = "export const toc = tocFor(data);"
TOC_RE = re.compile(r"export const toc = (\[\.\.\.)?tocFor\(data\)")
TAG = "<OntologyClass data={data}"


@lru_cache(maxsize=None)
def load(path: Path = MAPPING) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def docs_for_term(iri: str, mapping: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    mapping = mapping if mapping is not None else load()
    return [mapping["docs"][doc_id] for doc_id in mapping["terms"].get(iri, [])]


def wire(page: str, iri: str, mapping: dict[str, Any] | None = None) -> str:
    docs = docs_for_term(iri, mapping)
    if not docs:
        return page
    toc = TOC_RE.search(page)
    if toc is None or TAG not in page:
        raise ValueError(f"term page of {iri} has no `{TOC}` or `{TAG}` to wire docs.naas.ai links into")
    export = "export const relatedDocs = " + json.dumps(docs, ensure_ascii=False, separators=(",", ":")) + ";"
    # The toc is either the template's `tocFor(data);` or, after #15's enrich
    # hook, `[...tocFor(data), ...extra sections];`.
    wired = export + "\n\nexport const toc = " + (toc.group(1) or "") + "tocFor(data, {relatedDocs})"
    page = page[: toc.start()] + wired + page[toc.end() :]
    return page.replace(TAG, TAG + " relatedDocs={relatedDocs}", 1)
