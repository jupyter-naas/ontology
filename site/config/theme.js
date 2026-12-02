// @ts-check
// Theme concerns: color mode, Prism syntax highlighting, global styles,
// fonts and the announcement bar.

const {themes: prismThemes} = require("prism-react-renderer");

/** Passed to the classic preset as `theme`. */
const presetTheme = {
  customCss: require.resolve("../src/css/custom.css"),
};

const colorMode = {
  defaultMode: "dark",
  disableSwitch: false,
};

const prism = {
  theme: prismThemes.github,
  darkTheme: prismThemes.dracula,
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

const fontFamily = {
  sans: ["San Francisco", "Arial", "sans-serif"],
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
