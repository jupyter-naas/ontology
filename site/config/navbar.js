// @ts-check
// Top navigation bar (themeConfig.navbar).
//
// The header markup is swizzled in site/src/theme/Navbar (after docs.naas.ai's
// DocsTopNav): `naas / Ontology` wordmark, product switcher, search, theme
// toggle and GitHub are rendered there. This file only lists the section
// tabs, which are also the links of the mobile menu.

/** @param {string} label @param {string} to @param {string} [activeBaseRegex] */
const tab = (label, to, activeBaseRegex) => ({
  label,
  to,
  position: /** @type {const} */ ("left"),
  ...(activeBaseRegex ? {activeBaseRegex} : {activeBasePath: to}),
});

const navbar = {
  title: "Naas Ontology",
  items: [
    tab("ABI", "/abi"),
    tab("Applications", "/applications"),
    tab("BFO", "/bfo"),
    tab("CCO", "/cco"),
    // Guides has no landing page of its own: link to its first guide, and keep
    // the tab active on every guide and on the generated category index.
    tab("Guides", "/guides/modeling-conventions", "^/(guides|category/guides)(/|$)"),
  ],
};

module.exports = {navbar};
