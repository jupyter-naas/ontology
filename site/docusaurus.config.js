// @ts-check
// Aggregator only: every concern lives in its own module under ./config/.
// Add new settings to the matching module, not here (see AGENTS.md).

const theme = require("./config/theme");
const {navbar} = require("./config/navbar");
const {footer} = require("./config/footer");
const seo = require("./config/seo");
const {sitemap} = require("./config/sitemap");
const routing = require("./config/routing");
const build = require("./config/build");
const markdown = require("./config/markdown");
const search = require("./config/search");
const futureConfig = require("./config/future");

/** @type {import('@docusaurus/types').Config} */
const config = {
  title: "Naas Ontology",
  tagline: "Classes and properties of BFO, CCO and ABI: definitions, hierarchy and IRIs.",
  favicon: "img/favicon.ico",

  // Production url of the site
  url: "https://ontology.naas.ai",
  baseUrl: routing.baseUrl,
  trailingSlash: routing.trailingSlash,

  organizationName: "jupyter-naas", // GitHub org
  projectName: "ontology", // GitHub repo

  onBrokenLinks: build.onBrokenLinks,
  onBrokenMarkdownLinks: build.onBrokenMarkdownLinks,

  headTags: seo.headTags,

  i18n: {
    defaultLocale: "en",
    locales: ["en"],
  },

  presets: [
    [
      "classic",
      /** @type {import('@docusaurus/preset-classic').Options} */
      ({
        docs: {
          sidebarPath: require.resolve("./sidebars.js"),
          routeBasePath: "/", // Serve docs from root URL
        },
        blog: false,
        theme: theme.presetTheme,
        sitemap,
      }),
    ],
  ],

  themes: markdown.themes,

  plugins: [...search.plugins, ...futureConfig.plugins],

  future: futureConfig.future,

  markdown: markdown.markdown,

  themeConfig:
    /** @type {import('@docusaurus/preset-classic').ThemeConfig} */
    ({
      announcementBar: theme.announcementBar,
      image: seo.image,
      metadata: seo.metadata,
      prism: theme.prism,
      algolia: search.algolia,
      fontFamily: theme.fontFamily,
      colorMode: theme.colorMode,
      navbar,
      footer,
    }),
};

module.exports = config;
