// @ts-check
// SEO concerns: social sharing image, site-wide <meta> tags and extra <head>
// tags (issue #10, ADR 0001 D2).
//
// Per-page tags (<title>, description, keywords, canonical, og:url, og:title,
// og:type=article on term pages) come from the page front matter and, for the
// generated term pages, from generator/meta.py.

// Social sharing image (themeConfig.image). Docusaurus turns it into the
// absolute og:image and twitter:image URLs of every page. Static 1200x630 PNG;
// see the PR of #10 for the HTML card it is rendered from.
const image = "img/og.png";

// themeConfig.metadata: tags shared by every page. Pages can override them
// (e.g. og:type) with a <head> block.
const metadata = [
  // Fallback for pages without their own description (e.g. /search).
  {
    name: "description",
    content:
      "Search and browse the Naas Ontology: BFO, CCO, ABI and application classes and properties, with definitions, hierarchy and IRIs.",
  },
  {property: "og:site_name", content: "Naas"},
  {property: "og:type", content: "website"},
  {property: "og:locale", content: "en_US"},
  {property: "og:image:width", content: "1200"},
  {property: "og:image:height", content: "630"},
  {property: "og:image:type", content: "image/png"},
  {property: "og:image:alt", content: "Naas Ontology: classes and properties of BFO, CCO and ABI"},
  {name: "twitter:card", content: "summary_large_image"},
  {name: "twitter:site", content: "@naasailife"},
  {name: "twitter:image:alt", content: "Naas Ontology: classes and properties of BFO, CCO and ABI"},
];

// Top-level `headTags` (none yet; Docusaurus default is []).
/** @type {import('@docusaurus/types').Config['headTags']} */
const headTags = [];

module.exports = {image, metadata, headTags};
