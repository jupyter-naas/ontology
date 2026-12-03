// @ts-check
// Site footer (themeConfig.footer).
//
// Same links and icons as docs.naas.ai's footer (naas_docs/src/components/
// Footer.tsx). The markup is swizzled in site/src/theme/Footer: links with an
// `icon` render as icon-only links labelled by their `label`.

const SITE = "https://naas.ai";

const footer = {
  copyright: `© ${new Date().getFullYear()} NaasAI, Inc. Naas Ontology is MIT licensed.`,
  links: [
    {label: "naas.ai", href: SITE},
    {label: "Status", href: "https://stats.uptimerobot.com/8PHhE3sDdg"},
    {label: "Terms", href: `${SITE}/terms`},
    {label: "Privacy", href: `${SITE}/privacy`},
    {label: "GitHub", href: "https://github.com/jupyter-naas", icon: "github"},
    {label: "X", href: "https://x.com/naasailife", icon: "x"},
    {label: "LinkedIn", href: "https://www.linkedin.com/company/naas-ai/", icon: "linkedin"},
    {label: "YouTube", href: "https://www.youtube.com/@naas-ai", icon: "youtube"},
  ],
};

module.exports = {footer};
