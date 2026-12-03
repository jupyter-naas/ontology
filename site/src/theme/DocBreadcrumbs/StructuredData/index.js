/**
 * Swizzled (ejected) from @docusaurus/theme-classic 3.8.1 for #11.
 *
 * BreadcrumbList JSON-LD of the hand-written doc pages, following the visible
 * breadcrumb: Home, then every sidebar category or doc that has its own page.
 * Changes from the original:
 * - URLs are the canonical ADR 0001 D4 form (absolute, percent-encoded, no
 *   trailing slash), so they match the canonical tag and the sitemap;
 * - the Home item is included, as in the visible breadcrumb;
 * - `/category/*` generated-index pages are skipped: they redirect to the
 *   section landing page and are not in the sitemap (ADR D6);
 * - no list on the home page itself, nor on `/category/*` pages.
 *
 * Generated class and property pages don't render <DocBreadcrumbs> (#8):
 * generator/jsonld.py writes their BreadcrumbList from the term's
 * primary-parent chain (ADR D3).
 */
import React from 'react';
import {useLocation} from '@docusaurus/router';
import JsonLd, {canonicalUrl} from '@site/src/components/JsonLd';

const HOME = {label: 'Home', href: '/'};

export function breadcrumbItems(breadcrumbs, permalink) {
  const linked = breadcrumbs.filter(
    (item) =>
      item.href &&
      !(item.type === 'category' && item.linkUnlisted) &&
      !item.href.startsWith('/category/'),
  );
  const items = [];
  for (const item of [HOME, ...linked]) {
    const url = canonicalUrl(item.href);
    if (items.length && items[items.length - 1].url === url) continue;
    items.push({name: item.label, url});
  }
  const pageUrl = canonicalUrl(permalink);
  if (items[items.length - 1].url !== pageUrl) return [];
  return items;
}

export default function DocBreadcrumbsStructuredData({breadcrumbs}) {
  // Not useDoc(): category generated-index pages render breadcrumbs too.
  const {pathname} = useLocation();
  const items = breadcrumbItems(breadcrumbs, pathname);
  if (items.length < 2) return null;
  const pageUrl = items[items.length - 1].url;
  return (
    <JsonLd
      data={{
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        '@id': `${pageUrl}#breadcrumb`,
        itemListElement: items.map((item, index) => ({
          '@type': 'ListItem',
          position: index + 1,
          name: item.name,
          item: item.url,
        })),
      }}
    />
  );
}
