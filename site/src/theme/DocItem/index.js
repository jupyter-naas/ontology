/**
 * Swizzled (ejected) from @docusaurus/theme-classic 3.8.1 for #8.
 * Change: provides the term data of generated class and property pages
 * (`export const ontologyTerm` in the MDX page) to DocItem/Layout and
 * DocItem/Content through OntologyTermContext. Other pages are unchanged.
 */
import React from 'react';
import {HtmlClassNameProvider} from '@docusaurus/theme-common';
import {DocProvider} from '@docusaurus/plugin-content-docs/client';
import DocItemMetadata from '@theme/DocItem/Metadata';
import DocItemLayout from '@theme/DocItem/Layout';
import {OntologyTermContext} from './termContext';
import SiteJsonLd from '@site/src/components/JsonLd/Site'; // #11: WebSite + Organization JSON-LD

export default function DocItem(props) {
  const term = props.content.ontologyTerm || null;
  const docHtmlClassName = `docs-doc-id-${props.content.metadata.id}`;
  const MDXComponent = props.content;
  return (
    <DocProvider content={props.content}>
      <OntologyTermContext.Provider value={term}>
        <HtmlClassNameProvider className={docHtmlClassName}>
          <DocItemMetadata />
          <SiteJsonLd />
          <DocItemLayout>
            <MDXComponent />
          </DocItemLayout>
        </HtmlClassNameProvider>
      </OntologyTermContext.Provider>
    </DocProvider>
  );
}
