/**
 * Swizzled (ejected) from @docusaurus/theme-classic 3.8.1 for #8.
 * Change: no synthetic H1 on class and property pages, whose H1 is rendered
 * by <OntologyClass> under its breadcrumb (one H1 per page).
 */
import React from 'react';
import clsx from 'clsx';
import {ThemeClassNames} from '@docusaurus/theme-common';
import {useDoc} from '@docusaurus/plugin-content-docs/client';
import Heading from '@theme/Heading';
import MDXContent from '@theme/MDXContent';
import {useOntologyTerm} from '../termContext';

function useSyntheticTitle() {
  const {metadata, frontMatter, contentTitle} = useDoc();
  const term = useOntologyTerm();
  const shouldRender = !term && !frontMatter.hide_title && typeof contentTitle === 'undefined';
  if (!shouldRender) {
    return null;
  }
  return metadata.title;
}

export default function DocItemContent({children}) {
  const syntheticTitle = useSyntheticTitle();
  return (
    <div className={clsx(ThemeClassNames.docs.docMarkdown, 'markdown')}>
      {syntheticTitle && (
        <header>
          <Heading as="h1">{syntheticTitle}</Heading>
        </header>
      )}
      <MDXContent>{children}</MDXContent>
    </div>
  );
}
