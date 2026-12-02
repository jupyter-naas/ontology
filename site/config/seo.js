// @ts-check
// SEO concerns: social sharing image, <meta> tags and extra <head> tags.

// Social sharing image (themeConfig.image)
const image = "img/landing-screensaver.gif";

// themeConfig.metadata
const metadata = [
  {name: "twitter:card", content: "summary_large_image"},
  {name: "twitter:image", content: "https://ontology.naas.ai/img/landing-screensaver.gif"},
  {property: "og:image", content: "https://ontology.naas.ai/img/landing-screensaver.gif"},
  {property: "og:image:width", content: "1200"},
  {property: "og:image:height", content: "630"},
  {property: "og:type", content: "website"},
];

// Top-level `headTags` (none yet; Docusaurus default is []).
/** @type {import('@docusaurus/types').Config['headTags']} */
const headTags = [];

module.exports = {image, metadata, headTags};
