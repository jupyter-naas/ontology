// @ts-check
// Theme concerns: color mode, Prism syntax highlighting, global styles,
// fonts and the announcement bar.

// Self-hosted fonts (@fontsource, `font-display: swap`): no request to Google
// Fonts. Inter for text, JetBrains Mono for code, Comfortaa for the wordmark.
// Each file declares every subset with a `unicode-range`, so browsers only
// download the subsets a page uses.
const fontFiles = [
  "@fontsource/inter/400.css",
  "@fontsource/inter/500.css",
  "@fontsource/inter/600.css",
  "@fontsource/inter/700.css",
  "@fontsource/jetbrains-mono/400.css",
  "@fontsource/jetbrains-mono/500.css",
  "@fontsource/comfortaa/700.css",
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

const colorMode = {
  defaultMode: "dark",
  disableSwitch: false,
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
  additionalLanguages: [
    "turtle", // RDF Turtle format for ontologies
    "sparql", // SPARQL query language
    "bash", // Shell scripts
    "powershell", // PowerShell for Windows users
    "python", // Python for ontology processing
    "java", // Java for ontology tools
    "csharp", // C# for .NET ontology applications
    "yaml", // YAML for configuration files
    "json", // JSON for data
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

// Announcement bar for work in progress
const announcementBar = {
  id: "wip_announcement",
  content:
    '🚧 This ontology documentation is currently <strong>Work in Progress</strong> - Content and structure may change frequently',
  backgroundColor: "#fff3cd",
  textColor: "#856404",
  isCloseable: true,
};

module.exports = {presetTheme, colorMode, prism, fontFamily, announcementBar};
