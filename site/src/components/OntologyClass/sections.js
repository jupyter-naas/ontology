/**
 * The sections of a term page, in order, with their heading ids. Both the
 * component and the page's table of contents (`tocFor`, exported by the MDX
 * page as `toc`) read this list, so they always agree. A section that has
 * nothing to show is left out (no "Not defined." placeholders).
 */

const isEmpty = (list) => !list || list.length === 0;

/** Key of a `{label, url, iri?}` link, for React lists. */
export const refKey = (ref) => (ref ? ref.url || ref.iri || ref.label : '');

export function directProperties(data) {
  return data.properties || [];
}

/** `[{owner, rows: [{label, url, range}], total}]`, closest ancestor first. */
export function inheritedGroups(data) {
  return data.inherited || [];
}

export function hasHierarchy(data) {
  return !isEmpty(data.breadcrumb) || !isEmpty(data.parents) || !isEmpty(data.children);
}

export function hasNotes(data) {
  return (
    !isEmpty(data.scope_notes) ||
    !isEmpty(data.comments) ||
    !isEmpty(data.definition_sources)
  );
}

/**
 * @param {object} data per-term JSON (generator/README.md)
 * @param {{relatedDocs?: Array<object>}} [options]
 * @returns {Array<{id: string, title: string, level: 2 | 3}>}
 */
export function sectionsFor(data, options = {}) {
  const out = [];
  const add = (present, id, title, level = 2) => {
    if (present) out.push({id, title, level});
  };
  const isClass = data.kind === 'class';

  add(hasHierarchy(data), 'hierarchy', 'Hierarchy');

  if (isClass) {
    const direct = directProperties(data);
    const inherited = inheritedGroups(data);
    const rangeOf = data.range_of || [];
    add(direct.length || inherited.length || rangeOf.length, 'properties', 'Properties');
    add(direct.length, 'declared-properties', 'Declared on this class', 3);
    add(inherited.length, 'inherited-properties', 'Inherited properties', 3);
    add(rangeOf.length, 'range-of', 'Used as the range of', 3);
    const axioms = !isEmpty(data.equivalent_to) || !isEmpty(data.restrictions) || !isEmpty(data.disjoint_with);
    add(axioms, 'axioms', 'Logical axioms');
    add(!isEmpty(data.equivalent_to), 'equivalent-to', 'Equivalent to', 3);
    add(!isEmpty(data.restrictions), 'restrictions', 'Restrictions', 3);
    add(!isEmpty(data.disjoint_with), 'disjoint-with', 'Disjoint with', 3);
  } else {
    add(!isEmpty(data.domain) || !isEmpty(data.range), 'domain-range', 'Domain and range');
  }

  add(hasNotes(data), 'notes', 'Notes');
  add(true, 'examples', 'Examples');

  const relatedDocs = options.relatedDocs || [];
  const siblings = data.siblings || [];
  add(siblings.length || relatedDocs.length, 'related', 'Related');
  add(siblings.length, 'siblings', isClass ? 'Sibling classes' : 'Sibling properties', 3);
  add(relatedDocs.length, 'docs-naas-ai', 'On docs.naas.ai', 3);
  return out;
}

const escapeHtml = (text) =>
  text.replace(/[&<>"']/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]);

/** Docusaurus TOC items (`{value, id, level}`; `value` is HTML). */
export function tocFor(data, options = {}) {
  return sectionsFor(data, options).map(({id, title, level}) => ({
    value: escapeHtml(title),
    id,
    level,
  }));
}
