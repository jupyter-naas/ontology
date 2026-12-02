// @ts-check
// Routing concerns: base URL and trailing-slash policy.

// Set the /<baseUrl>/ pathname under which the site is served.
const baseUrl = "/";

// `undefined` = Docusaurus default (current behaviour).
/** @type {boolean | undefined} */
const trailingSlash = undefined;

module.exports = {baseUrl, trailingSlash};
