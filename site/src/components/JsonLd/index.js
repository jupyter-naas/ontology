/**
 * <JsonLd data={...} />: one `<script type="application/ld+json">` in the
 * page `<head>`, through @docusaurus/Head (issue #11).
 *
 * Term pages (classes and properties) don't use it: generator/jsonld.py writes
 * their JSON-LD straight into the MDX `<head>` block. This component renders
 * the site-wide nodes (see ./Site.js) and the BreadcrumbList of hand-written
 * pages (src/theme/DocBreadcrumbs/StructuredData).
 */
import React from 'react';
import Head from '@docusaurus/Head';

export const SITE_URL = 'https://ontology.naas.ai';

/** JSON text safe inside a <script> element (same escaping as generator/jsonld.py). */
export function toJson(data) {
  return JSON.stringify(data)
    .replace(/</g, '\\u003c')
    .replace(/>/g, '\\u003e')
    .replace(/&/g, '\\u0026');
}

/**
 * Absolute URL of a site path in the ADR 0001 D4 form: no trailing slash (the
 * root `/` is the only URL with one), each segment percent-encoded once.
 */
export function canonicalUrl(path) {
  let clean = path.split(/[?#]/)[0].replace(/\/+$/, '') || '/';
  clean = clean
    .split('/')
    .map((segment) => encodeURIComponent(safeDecode(segment)))
    .join('/');
  return SITE_URL + clean;
}

function safeDecode(segment) {
  try {
    return decodeURIComponent(segment);
  } catch {
    return segment;
  }
}

export default function JsonLd({data}) {
  return (
    <Head>
      <script type="application/ld+json">{toJson(data)}</script>
    </Head>
  );
}
