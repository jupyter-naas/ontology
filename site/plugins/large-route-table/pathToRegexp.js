// See index.js (3). Drop-in for path-to-regexp 1.x, the version react-router 5
// compiles route paths with (`matchPath`). Docusaurus matches the current URL
// against the whole route table three or four times per page load (location
// normalisation, preload, <DocRoot>, <Switch>), and react-router turns each
// route path into a RegExp: ~3,600 regexps parsed, built, then compiled twice
// by V8 (interpreter, then native code on the second exec).
//
// For a static path (no parameter, wildcard or group, which is every doc
// route), this module returns a RegExp with the same source, flags and keys,
// whose exec() compares strings instead of running the regexp. The result is
// the one the regexp would give (see pathToRegexp.test.js). Anything else
// (dynamic paths, arrays, RegExps, unknown options) goes to the original.

// In the bundles, index.js resolves this to react-router's own copy.
const original = require('path-to-regexp');

// Characters with no special meaning in path-to-regexp 1.x (its PATH_REGEXP
// needs `\`, `:`, `(` or `*`). Restricted to ASCII, where the `i` flag of a
// non-unicode regexp folds exactly A-Z to a-z and nothing else.
const STATIC_PATH = /^[A-Za-z0-9\-._~/%!$&'+,;=@]*$/;
const KNOWN_OPTIONS = new Set(['end', 'strict', 'sensitive']);

// Same escaping as path-to-regexp's escapeString().
const escapeString = (str) => str.replace(/([.+*?=^!:${}()[\]|/\\])/g, '\\$1');

function asciiLower(code) {
  return code >= 65 && code <= 90 ? code + 32 : code;
}

function startsWithPath(input, base, sensitive) {
  if (input.length < base.length) return false;
  if (sensitive) return input.startsWith(base);
  for (let i = 0; i < base.length; i++) {
    if (asciiLower(input.charCodeAt(i)) !== asciiLower(base.charCodeAt(i))) return false;
  }
  return true;
}

class StaticPathRegExp extends RegExp {
  // RegExp methods that build a new regexp (String#split, matchAll) get a
  // plain one, with the real pattern.
  static get [Symbol.species]() {
    return RegExp;
  }

  constructor(source, flags, match) {
    super(source, flags);
    this.match = match;
  }

  exec(input) {
    const str = String(input);
    const length = this.match(str);
    if (length < 0) return null;
    const result = [str.slice(0, length)];
    result.index = 0;
    result.input = str;
    result.groups = undefined;
    return result;
  }
}

// Mirrors tokensToRegExp() for a path made of a single string token:
//   '^' + escaped [strict ? '' : minus trailing '/' + '(?:\/(?=$))?']
//       + (end ? '$' : strict && endsWithSlash ? '' : '(?=\/|$)')
// match(str) returns the length of the match, or -1.
function staticPathToRegexp(path, keys, options) {
  const strict = !!options.strict;
  const end = options.end !== false;
  const sensitive = !!options.sensitive;
  const endsWithSlash = path.endsWith('/');
  const base = !strict && endsWithSlash ? path.slice(0, -1) : path;

  let source = escapeString(base);
  if (!strict) source += '(?:\\/(?=$))?';
  if (end) source += '$';
  else if (!(strict && endsWithSlash)) source += '(?=\\/|$)';

  const match = (str) => {
    if (!startsWithPath(str, base, sensitive)) return -1;
    let i = base.length;
    // Optional trailing slash, only as the last character.
    if (!strict && i === str.length - 1 && str.charCodeAt(i) === 47) i += 1;
    if (end) return i === str.length ? i : -1;
    if (strict && endsWithSlash) return i;
    return i === str.length || str.charCodeAt(i) === 47 ? i : -1;
  };

  const regexp = new StaticPathRegExp('^' + source, sensitive ? '' : 'i', match);
  regexp.keys = keys;
  return regexp;
}

function pathToRegexp(path, keys, options) {
  let opts = options;
  let keyList = keys;
  if (!Array.isArray(keyList)) {
    opts = keyList || opts;
    keyList = [];
  }
  opts = opts || {};
  if (
    typeof path === 'string' &&
    STATIC_PATH.test(path) &&
    Object.keys(opts).every((key) => KNOWN_OPTIONS.has(key))
  ) {
    return staticPathToRegexp(path, keyList, opts);
  }
  return original(path, keys, options);
}

module.exports = pathToRegexp;
module.exports.parse = original.parse;
module.exports.compile = original.compile;
module.exports.tokensToFunction = original.tokensToFunction;
module.exports.tokensToRegExp = original.tokensToRegExp;
