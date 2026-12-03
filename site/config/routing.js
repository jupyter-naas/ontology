// @ts-check
// Routing concerns: base URL and trailing-slash policy.

// Set the /<baseUrl>/ pathname under which the site is served.
const baseUrl = "/";

// ADR 0001 D4: no trailing slash. Docusaurus emits /cco/x.html, which
// Cloudflare Pages serves at /cco/x, and canonical, sitemap and og:url all use
// that form. The site root `/` is the only URL with a slash.
/** @type {boolean | undefined} */
const trailingSlash = false;

module.exports = {baseUrl, trailingSlash};
