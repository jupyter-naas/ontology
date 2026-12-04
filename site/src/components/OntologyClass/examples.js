/**
 * Turtle and SPARQL examples built from a term's JSON data. They only use
 * facts from the data (the term's IRI, its declared properties and their
 * ranges, a property's domain and range), with placeholder individuals in
 * the `ex:` namespace.
 */

const NAMESPACES = [
  ['bfo', 'http://purl.obolibrary.org/obo/BFO_'],
  ['obo', 'http://purl.obolibrary.org/obo/'],
  ['cco', 'https://www.commoncoreontologies.org/'],
  ['abi', 'http://ontology.naas.ai/abi/'],
  ['xsd', 'http://www.w3.org/2001/XMLSchema#'],
  ['rdf', 'http://www.w3.org/1999/02/22-rdf-syntax-ns#'],
  ['rdfs', 'http://www.w3.org/2000/01/rdf-schema#'],
  ['owl', 'http://www.w3.org/2002/07/owl#'],
  ['skos', 'http://www.w3.org/2004/02/skos/core#'],
];
// `bfo:` would need the `BFO_` part in the namespace, which is unusual:
// BFO terms use the standard `obo:` prefix instead.
const USABLE = NAMESPACES.filter(([prefix]) => prefix !== 'bfo');
const EX = ['ex', 'https://example.org/'];
const LOCAL_NAME = /^[A-Za-z_][A-Za-z0-9_-]*$/;

class Prefixes {
  constructor() {
    this.used = new Map();
  }

  /** Prefixed name if the IRI is in a known namespace, else `<iri>`. */
  term(iri) {
    for (const [prefix, ns] of USABLE) {
      if (iri.startsWith(ns)) {
        const local = iri.slice(ns.length);
        if (LOCAL_NAME.test(local)) {
          this.used.set(prefix, ns);
          return `${prefix}:${local}`;
        }
      }
    }
    return `<${iri}>`;
  }

  ex(local) {
    this.used.set(EX[0], EX[1]);
    return `${EX[0]}:${local}`;
  }

  declarations(keyword) {
    const order = [...USABLE, EX].map(([p]) => p);
    return [...this.used.entries()]
      .sort((a, b) => order.indexOf(a[0]) - order.indexOf(b[0]))
      .map(([prefix, ns]) =>
        keyword === 'turtle' ? `@prefix ${prefix}: <${ns}> .` : `PREFIX ${prefix}: <${ns}>`,
      );
  }
}

/** camelCase local name for a placeholder individual. */
function individual(label, n = 1) {
  const words = (label || 'thing')
    .normalize('NFKD')
    .replace(/[^A-Za-z0-9 ]+/g, ' ')
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 4);
  const name = words
    .map((w, i) => (i === 0 ? w.toLowerCase() : w.charAt(0).toUpperCase() + w.slice(1).toLowerCase()))
    .join('');
  return `${/^[A-Za-z]/.test(name) ? name : `x${name}`}${n}`;
}

const XSD = 'http://www.w3.org/2001/XMLSchema#';
const SAMPLE_LITERALS = {
  string: '"Example"',
  boolean: 'true',
  integer: '1',
  int: '1',
  nonNegativeInteger: '1',
  positiveInteger: '1',
  decimal: '1.0',
  float: '"1.0"^^xsd:float',
  double: '"1.0"^^xsd:double',
  dateTime: '"2026-01-01T00:00:00Z"^^xsd:dateTime',
  dateTimeStamp: '"2026-01-01T00:00:00Z"^^xsd:dateTimeStamp',
  date: '"2026-01-01"^^xsd:date',
  anyURI: '"https://example.org/"^^xsd:anyURI',
};

/** The single named range of a property row, or null. */
function namedRange(range) {
  return range && range.length === 1 && range[0].type === 'ref' ? range[0] : null;
}

function literalFor(range, prefixes) {
  const ref = namedRange(range);
  if (ref && ref.iri.startsWith(XSD)) {
    const local = ref.iri.slice(XSD.length);
    const sample = SAMPLE_LITERALS[local];
    if (sample) {
      if (sample.includes('^^xsd:')) prefixes.term(ref.iri);
      return sample;
    }
  }
  return '"Example"';
}

function lineComment(label) {
  return label ? `  # ${label.replace(/[\r\n]+/g, ' ')}` : '';
}

/** Turtle example for a class: one instance, with up to 2 declared properties. */
function classTurtle(data) {
  const p = new Prefixes();
  const cls = p.term(data.iri);
  const me = p.ex(individual(data.label));
  p.term('http://www.w3.org/2000/01/rdf-schema#label');
  const lines = [`${me} a ${cls} ;${lineComment(data.label)}`];
  const statements = [`    rdfs:label "Example ${data.label.replace(/"/g, '\\"')}"`];
  const extra = [];
  const taken = new Set([individual(data.label)]);
  const rows = (data.properties || []).filter((r) => !r.inherited_from && r.property_type !== 'annotation');
  rows.slice(0, 2).forEach((row) => {
    const prop = p.term(row.property.iri);
    if (row.property_type === 'datatype') {
      statements.push(`    ${prop} ${literalFor(row.range, p)}${lineComment(row.property.label)}`);
      return;
    }
    const range = namedRange(row.range);
    const base = range ? range.label : 'thing';
    let n = 1;
    while (taken.has(individual(base, n))) n += 1;
    taken.add(individual(base, n));
    const target = p.ex(individual(base, n));
    statements.push(`    ${prop} ${target}${lineComment(row.property.label)}`);
    if (range) extra.push(`${target} a ${p.term(range.iri)} .${lineComment(range.label)}`);
  });
  // Separators go before trailing comments: `a ;  # label`, not `a  # label ;`.
  const body = statements.map((s, i) => {
    const end = i === statements.length - 1 ? ' .' : ' ;';
    const hash = s.indexOf('  # ');
    return hash === -1 ? s + end : s.slice(0, hash) + end + s.slice(hash);
  });
  return [...p.declarations('turtle'), '', ...lines, ...body, ...(extra.length ? ['', ...extra] : [])].join('\n');
}

/** Turtle example for a property: one triple, typed by its named domain and range. */
function propertyTurtle(data) {
  const p = new Prefixes();
  const prop = p.term(data.iri);
  const domain = namedRange(data.domain);
  const range = namedRange(data.range);
  const subject = p.ex(individual(domain ? domain.label : 'subject'));
  const lines = [];
  if (domain) lines.push(`${subject} a ${p.term(domain.iri)} .${lineComment(domain.label)}`);
  if (data.property_type === 'object') {
    const objectBase = range ? range.label : 'object';
    const sameName = individual(objectBase) === individual(domain ? domain.label : 'subject');
    const object = p.ex(individual(objectBase, sameName ? 2 : 1));
    if (range) lines.push(`${object} a ${p.term(range.iri)} .${lineComment(range.label)}`);
    lines.push('', `${subject} ${prop} ${object} .${lineComment(data.label)}`);
  } else {
    lines.push('', `${subject} ${prop} ${literalFor(data.range, p)} .${lineComment(data.label)}`);
  }
  return [...p.declarations('turtle'), '', ...lines.filter((l, i) => l !== '' || i > 0)].join('\n');
}

function classSparql(data) {
  const p = new Prefixes();
  const cls = p.term(data.iri);
  p.term('http://www.w3.org/2000/01/rdf-schema#label');
  return [
    ...p.declarations('sparql'),
    '',
    `# Instances of ${data.label}, including instances of its subclasses`,
    'SELECT ?item ?label WHERE {',
    `  ?item a/rdfs:subClassOf* ${cls} .`,
    '  OPTIONAL { ?item rdfs:label ?label }',
    '}',
    'LIMIT 100',
  ].join('\n');
}

function propertySparql(data) {
  const p = new Prefixes();
  const prop = p.term(data.iri);
  const [s, o] = data.property_type === 'annotation' ? ['?term', '?value'] : ['?subject', '?object'];
  return [
    ...p.declarations('sparql'),
    '',
    `# Pairs linked by "${data.label}"`,
    `SELECT ${s} ${o} WHERE {`,
    `  ${s} ${prop} ${o} .`,
    '}',
    'LIMIT 100',
  ].join('\n');
}

/** @returns {{turtle: string, sparql: string}} */
export function examplesFor(data) {
  if (data.kind === 'class') {
    return {turtle: classTurtle(data), sparql: classSparql(data)};
  }
  return {turtle: propertyTurtle(data), sparql: propertySparql(data)};
}
