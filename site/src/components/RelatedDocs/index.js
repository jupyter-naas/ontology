/**
 * "Learn more on docs.naas.ai" links (#16).
 *
 * The links live in `mapping.json`, next to this file:
 * - `docs`: every docs.naas.ai page we link to, by id (`{title, href, description}`);
 * - `pages`: hand-written page permalink -> doc ids (hub and editorial pages);
 * - `terms`: class or property IRI -> doc ids (term pages, wired by
 *   `generator/related_docs.py` into `<OntologyClass relatedDocs>`).
 *
 * Usage at the end of a hand-written page:
 *
 *   ## Learn more on docs.naas.ai
 *
 *   import RelatedDocs from '@site/src/components/RelatedDocs';
 *
 *   <RelatedDocs />
 *
 * Without props the component reads the current doc's permalink. A page that
 * is not in `mapping.json` fails the build, so a heading never ends up empty.
 */
import React from 'react';
import {useDoc} from '@docusaurus/plugin-content-docs/client';
import mapping from './mapping.json';
import styles from './styles.module.css';

/** `/ontology-essentials/top-level/` -> `/ontology-essentials/top-level`. */
export function pageKey(permalink) {
  const path = (permalink || '/').split(/[?#]/)[0];
  return path.length > 1 ? path.replace(/\/+$/, '') : '/';
}

/** `[{title, href, description}]` for a list of doc ids. */
export function docsFor(ids) {
  return (ids || []).map((id) => {
    const doc = mapping.docs[id];
    if (!doc) throw new Error(`RelatedDocs: unknown docs.naas.ai page id "${id}" (see mapping.json)`);
    return doc;
  });
}

/** Related docs.naas.ai pages of a hand-written page, by permalink. */
export function relatedDocsForPage(permalink) {
  return docsFor(mapping.pages[pageKey(permalink)]);
}

/** Related docs.naas.ai pages of a term, by IRI (empty when none). */
export function relatedDocsForTerm(iri) {
  return docsFor(mapping.terms[iri]);
}

export function RelatedDocsList({docs}) {
  return (
    <ul className={styles.list}>
      {docs.map((doc) => (
        <li key={doc.href} className={styles.item}>
          <a className={styles.link} href={doc.href}>
            <span className={styles.title}>{doc.title}</span>
            {doc.description ? <span className={styles.description}>{doc.description}</span> : null}
          </a>
          <span className={styles.host} aria-hidden="true">
            docs.naas.ai
          </span>
        </li>
      ))}
    </ul>
  );
}

/**
 * @param {{page?: string, ids?: string[]}} props `ids` picks docs explicitly;
 *   `page` overrides the permalink used to look the page up in `mapping.json`.
 */
export default function RelatedDocs({page, ids}) {
  const {metadata} = useDoc();
  const key = pageKey(page || metadata.permalink);
  if (!ids && !mapping.pages[key]) {
    throw new Error(`RelatedDocs: no entry for page "${key}" in src/components/RelatedDocs/mapping.json`);
  }
  const docs = ids ? docsFor(ids) : relatedDocsForPage(key);
  return (
    <nav className={styles.related} aria-label="Related pages on docs.naas.ai" data-related-docs={key}>
      <RelatedDocsList docs={docs} />
    </nav>
  );
}
