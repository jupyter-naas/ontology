// @ts-check
// Theme concerns: color mode, Prism syntax highlighting, global styles,
// fonts and the announcement bar.

// Self-hosted fonts (@fontsource, `font-display: swap`): no request to Google
// Fonts. Inter for text, JetBrains Mono for code, Comfortaa for the wordmark.
// Only the `latin` subset is imported (#17): the all-subsets files declare ~40
// @font-face rules, and webpack inlined every subset file under 10 KB as
// base64, which made the render-blocking stylesheet ~345 KB gzipped. Characters
// outside Latin-1 fall back to the next font of the stack.
const fontFiles = [
  "@fontsource/inter/latin-400.css",
  "@fontsource/inter/latin-500.css",
  "@fontsource/inter/latin-600.css",
  "@fontsource/inter/latin-700.css",
  "@fontsource/jetbrains-mono/latin-400.css",
  "@fontsource/jetbrains-mono/latin-500.css",
  "@fontsource/comfortaa/latin-700.css",
];

/** Passed to the classic preset as `theme`. */
const presetTheme = {
  customCss: [
    ...fontFiles.map((file) => require.resolve(file)),
    // Design tokens copied from docs.naas.ai (source path + SHA in the file).
    require.resolve("../src/css/tokens.css"),
    // Token mapping onto Docusaurus `--ifm-*` variables, and content styles.
    require.resolve("../src/css/custom.css"),
  ],
};

// Light by default, whatever the OS preference; the navbar switch still
// offers dark, and a reader's choice is remembered.
const colorMode = {
  defaultMode: "light",
  disableSwitch: false,
  respectPrefersColorScheme: false,
};

// Code blocks stay dark in both themes, like docs.naas.ai: GitHub Dark
// highlight colors on the `--code-bg` token of each theme (see tokens.css).
// prism-react-renderer has no GitHub Dark theme, so it is defined here.
/** @param {string} backgroundColor */
const naasCodeTheme = (backgroundColor) => ({
  plain: {color: "#e4e4e7", backgroundColor},
  styles: [
    {types: ["comment", "prolog", "doctype", "cdata"], style: {color: "#8b949e", fontStyle: "italic"}},
    {types: ["punctuation"], style: {color: "#c9d1d9"}},
    {types: ["keyword", "operator", "important", "atrule", "rule"], style: {color: "#ff7b72"}},
    {types: ["string", "char", "attr-value", "regex", "inserted", "url"], style: {color: "#a5d6ff"}},
    {types: ["number", "boolean", "constant", "symbol", "builtin", "property"], style: {color: "#79c0ff"}},
    {types: ["function", "class-name", "maybe-class-name"], style: {color: "#d2a8ff"}},
    {types: ["variable", "attr-name", "parameter"], style: {color: "#ffa657"}},
    {types: ["tag", "selector", "namespace", "prefix"], style: {color: "#7ee787"}},
    {types: ["deleted"], style: {color: "#ffa198"}},
    {types: ["italic"], style: {fontStyle: "italic"}},
    {types: ["bold", "important"], style: {fontWeight: "bold"}},
  ],
});

const prism = {
  theme: naasCodeTheme("#18181b"), // light theme --code-bg
  darkTheme: naasCodeTheme("#0f0f12"), // dark theme --code-bg
  // Only languages the docs use that prism-react-renderer doesn't bundle
  // (it already has JSON, Python, YAML, JSX...). Each extra grammar is loaded
  // and registered in main.js on every page load (issue #17): bash,
  // PowerShell, Java and C# were never used.
  additionalLanguages: [
    "turtle", // RDF Turtle format for ontologies
    "sparql", // SPARQL query language
  ],
  magicComments: [
    {
      className: "theme-code-block-highlighted-line",
      line: "highlight-next-line",
      block: {start: "highlight-start", end: "highlight-end"},
    },
  ],
};

// Informational only (not a Docusaurus option): the font stacks are applied
// in src/css/custom.css through --ifm-font-family-base / -monospace.
const fontFamily = {
  sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
  mono: ["JetBrains Mono", "ui-monospace", "monospace"],
};

// "Work in Progress" banner. Docusaurus puts it above the navbar; it is
// rendered under it instead (src/theme/Navbar, src/theme/AnnouncementBar).
const announcementBar = {
  id: "wip_announcement",
  content:
    '🚧 This ontology documentation is currently <strong>Work in Progress</strong> - Content and structure may change frequently',
  backgroundColor: "#fff3cd",
  textColor: "#856404",
  isCloseable: true,
};

module.exports = {presetTheme, colorMode, prism, fontFamily, announcementBar};
