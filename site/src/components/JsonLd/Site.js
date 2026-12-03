/**
 * Site-wide JSON-LD (issue #11, ADR 0001 D2): the `WebSite` "Naas Ontology"
 * (with its SearchAction) and its publisher, the `Organization` Naas shared
 * with docs.naas.ai. On an ontology landing page (`/bfo`, `/cco`, `/abi`,
 * `/applications`) it also describes the ontology's `DefinedTermSet`.
 *
 * Mounted once per doc page by src/theme/DocItem. The nodes come from
 * generator/jsonld.py (`site/src/data/ontology/_jsonld.json`, ~2 KB), the
 * same module that writes the term pages' JSON-LD, so the `@id`s match.
 */
import React from 'react';
import {useDoc} from '@docusaurus/plugin-content-docs/client';
import jsonld from '@site/src/data/ontology/_jsonld.json';
import JsonLd from './index';

export default function SiteJsonLd() {
  const {metadata} = useDoc();
  // Index docs keep a trailing slash in their permalink (`/cco/`).
  const termSet = jsonld.sets[metadata.permalink.replace(/\/+$/, '')];
  const graph = termSet ? [...jsonld.site, termSet] : jsonld.site;
  return <JsonLd data={{'@context': 'https://schema.org', '@graph': graph}} />;
}
