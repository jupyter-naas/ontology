// Differential tests for pathToRegexp.js against path-to-regexp 1.x.
//
// Run: npm --prefix site test (needs `npm ci` in site/).

const assert = require('node:assert/strict');
const path = require('node:path');
const {test} = require('node:test');

const wrapper = require('./pathToRegexp');

// react-router's own copy, the one the wrapper replaces in the bundles.
const reactRouterDir = path.dirname(require.resolve('react-router/package.json'));
const original = require(require.resolve('path-to-regexp', {paths: [reactRouterDir]}));

const PATHS = [
  '/',
  '',
  '/bfo/process',
  '/bfo/process/',
  '/ontology-essentials/top-level',
  '/cco/information-content-entity',
  '/abi/has-backing-data-source',
  '/search',
  '/a.b',
  '/a+b',
  '/A/MiXeD',
  '/caf%C3%A9',
  '//',
  '/x/',
  '/x//',
  '/kit',
];

const INPUTS = [
  '',
  '/',
  '//',
  '/bfo',
  '/bfo/',
  '/bfo/process',
  '/bfo/process/',
  '/bfo/process//',
  '/BFO/Process',
  '/bfo/process/x',
  '/bfo/processx',
  '/bfo/process.html',
  '/ontology-essentials/top-level',
  '/ontology-essentials/top-level/',
  '/ONTOLOGY-ESSENTIALS/TOP-LEVEL',
  '/cco/information-content-entity',
  '/abi/has-backing-data-source/',
  '/search',
  '/search/q',
  '/a.b',
  '/axb',
  '/a+b',
  '/aab',
  '/a/mixed',
  '/A/MiXeD/',
  '/caf%C3%A9',
  '/caf%c3%a9',
  '/x',
  '/x/',
  '/x//',
  '/x/y',
  // Non-ASCII look-alikes: the `i` flag does not fold them to ASCII.
  // U+212A KELVIN SIGN, U+0130 LATIN CAPITAL I WITH DOT, U+017F LONG S:
  // String#toLowerCase() would turn the first one into 'k'.
  '/bfo/\u212Aprocess',
  '/\u0130/x',
  '/s\u017Farch',
  '/\u212Ait',
  '/k\u0130t',
  '/KIT',
];

const OPTIONS = [];
for (const end of [true, false, undefined]) {
  for (const strict of [true, false, undefined]) {
    for (const sensitive of [true, false, undefined]) {
      const options = {};
      if (end !== undefined) options.end = end;
      if (strict !== undefined) options.strict = strict;
      if (sensitive !== undefined) options.sensitive = sensitive;
      OPTIONS.push(options);
    }
  }
}

function summary(match) {
  return match && {matched: match[0], groups: match.slice(1), index: match.index, input: match.input};
}

test('static paths: same source, flags, keys and exec results as path-to-regexp', () => {
  for (const p of PATHS) {
    for (const options of OPTIONS) {
      const expected = original(p, [], options);
      const keys = [];
      const actual = wrapper(p, keys, options);
      const label = `${JSON.stringify(p)} ${JSON.stringify(options)}`;
      assert.ok(actual instanceof RegExp, label);
      assert.equal(actual.source, expected.source, label);
      assert.equal(actual.flags, expected.flags, label);
      assert.equal(actual.keys, keys, label);
      assert.deepEqual(actual.keys, expected.keys, label);
      for (const input of INPUTS) {
        assert.deepEqual(summary(actual.exec(input)), summary(expected.exec(input)), `${label} exec ${JSON.stringify(input)}`);
        assert.equal(actual.test(input), expected.test(input), `${label} test ${JSON.stringify(input)}`);
      }
    }
  }
});

test('static paths take the fast path', () => {
  const regexp = wrapper('/bfo/process', [], {end: true, strict: false, sensitive: false});
  assert.notEqual(regexp.exec, RegExp.prototype.exec);
});

test('signature variants match path-to-regexp', () => {
  // (path), (path, options), (path, keys)
  for (const args of [['/bfo/process'], ['/bfo/process', {end: false}], ['/bfo/process', []]]) {
    const expected = original(...args);
    const actual = wrapper(...args);
    assert.equal(actual.source, expected.source);
    assert.equal(actual.flags, expected.flags);
  }
});

test('dynamic paths, arrays, RegExps and other options go to path-to-regexp', () => {
  const cases = [
    ['/user/:id', [], {end: true}],
    ['/docs/*', [], {}],
    ['/a/(\\d+)', [], {}],
    ['/a\\:b', [], {}],
    [['/a', '/b'], [], {}],
    [/^\/re$/, [], {}],
    ['/bfo/process', [], {delimiter: '.'}],
    ['*', [], {}],
  ];
  for (const [p, , options] of cases) {
    const expectedKeys = [];
    const actualKeys = [];
    const expected = original(p, expectedKeys, options);
    const actual = wrapper(p, actualKeys, options);
    assert.equal(actual.exec, RegExp.prototype.exec, String(p));
    assert.equal(actual.source, expected.source, String(p));
    assert.deepEqual(actualKeys, expectedKeys, String(p));
    for (const input of ['/user/42', '/docs/x/y', '/a/12', '/a:b', '/a', '/b', '/re', '/bfo/process']) {
      assert.deepEqual(summary(actual.exec(input)), summary(expected.exec(input)), `${p} exec ${input}`);
    }
  }
});

test('helpers are path-to-regexp’s own', () => {
  assert.equal(wrapper.compile, original.compile);
  assert.equal(wrapper.parse, original.parse);
  assert.equal(wrapper.tokensToFunction, original.tokensToFunction);
  assert.equal(wrapper.tokensToRegExp, original.tokensToRegExp);
  assert.equal(wrapper.compile('/user/:id')({id: 7}), '/user/7');
});

test('String#split and matchAll get a plain RegExp', () => {
  const regexp = wrapper('/x', [], {end: false});
  assert.deepEqual('a/x/b'.split(regexp), 'a/x/b'.split(original('/x', [], {end: false})));
});

test('react-router matchPath gives the same matches with the wrapper', () => {
  // Same computation as react-router 5 matchPath(), on both implementations.
  const matchPath = (impl, pathname, {path: p, exact = false, strict = false, sensitive = false}) => {
    const keys = [];
    const match = impl(p, keys, {end: exact, strict, sensitive}).exec(pathname);
    if (!match) return null;
    const [url, ...values] = match;
    const isExact = pathname === url;
    if (exact && !isExact) return null;
    return {path: p, url: p === '/' && url === '' ? '/' : url, isExact, params: keys.map((k, i) => [k.name, values[i]])};
  };
  for (const p of PATHS) {
    for (const exact of [true, false]) {
      for (const input of INPUTS) {
        const route = {path: p, exact};
        assert.deepEqual(matchPath(wrapper, input, route), matchPath(original, input, route), `${p} ${exact} ${input}`);
      }
    }
  }
});
