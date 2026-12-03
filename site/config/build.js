// @ts-check
// Build-time checks.
//
// Broken links fail the build (issue #13). `LINKS_SEVERITY` lets the
// dedicated link workflows (.github/workflows/links*.yml) downgrade this to a
// warning so lychee can report every broken link in one go; the normal
// `npm run build` (CI, Cloudflare Pages) always uses "throw".

/** @type {import('@docusaurus/types').ReportingSeverity} */
const severity = process.env.LINKS_SEVERITY === "warn" ? "warn" : "throw";

/** @type {import('@docusaurus/types').ReportingSeverity} */
const onBrokenLinks = severity;

/** @type {import('@docusaurus/types').ReportingSeverity} */
const onBrokenMarkdownLinks = severity;

module.exports = {onBrokenLinks, onBrokenMarkdownLinks};
