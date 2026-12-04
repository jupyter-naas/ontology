import React from 'react';
import clsx from 'clsx';
import Link from '@docusaurus/Link';
import useBaseUrl from '@docusaurus/useBaseUrl';
import Heading from '@theme/Heading';
import CodeBlock from '@theme/CodeBlock';
import CopyButton from './CopyButton';
import HierarchyList from './Hierarchy';
import PropertyTable from './PropertyTable';
import {Expr, ExprList, RefList, TermRef, upperFirst} from './Expr';
import {ChevronRight, Download, ExternalLink, FileCode} from './Icons';
import {examplesFor} from './examples';
import {directProperties, inheritedGroups, refKey, sectionsFor} from './sections';
import styles from './styles.module.css';

export {tocFor, sectionsFor} from './sections';
export {default as HierarchyList} from './Hierarchy';

const EXTERNAL_SOURCES = [
  ['BFO', 'http://purl.obolibrary.org/obo/BFO_'],
  ['CCO', 'https://www.commoncoreontologies.org/'],
];

function kindLabel(data) {
  if (data.kind === 'class') return 'Class';
  return data.property_type ? `${upperFirst(data.property_type)} property` : 'Property';
}

function parentLabel(isClass, count) {
  if (isClass) return count > 1 ? 'Parent classes' : 'Parent class';
  return count > 1 ? 'Parent properties' : 'Parent property';
}

const isUrl = (text) => /^https?:\/\/\S+$/.test(text);

/* ---------- Header ---------- */

function Breadcrumb({data, title}) {
  const crumbs = [
    {label: data.ontology_title, url: `/${data.ontology}`, key: 'ontology'},
    ...(data.breadcrumb || []).map((r) => ({label: upperFirst(r.label), url: r.url, key: refKey(r), iri: r.iri})),
  ];
  return (
    <nav aria-label="Breadcrumb" className={styles.crumbs}>
      <ol>
        {crumbs.map((crumb) => (
          <React.Fragment key={crumb.key}>
            <li>
              {crumb.url ? (
                <Link to={crumb.url}>{crumb.label}</Link>
              ) : (
                <span title={crumb.iri}>{crumb.label}</span>
              )}
            </li>
            <li aria-hidden="true" className={styles.crumbSep}>
              <ChevronRight />
            </li>
          </React.Fragment>
        ))}
        <li aria-current="page">{title}</li>
      </ol>
    </nav>
  );
}

function Header({data, title}) {
  const aliases = data.alt_labels || [];
  return (
    <header className={styles.header}>
      <Breadcrumb data={data} title={title} />
      <Heading as="h1" className={styles.title}>
        {title}
      </Heading>
      {data.definition ? <p className={styles.subtitle}>{data.definition}</p> : null}
      <div className={styles.badges}>
        <span className={clsx(styles.chip, styles.chipOntology)} data-ontology={data.ontology}>
          {data.ontology_title}
        </span>
        <span className={styles.chip}>{kindLabel(data)}</span>
        {data.deprecated ? <span className={clsx(styles.chip, styles.chipWarning)}>Deprecated</span> : null}
        {aliases.length > 0 ? (
          <span className={styles.aliases}>
            <span className={styles.aliasesLabel}>Also known as</span>
            {aliases.map((alias) => (
              <span key={alias} className={styles.chip}>
                {alias}
              </span>
            ))}
          </span>
        ) : null}
      </div>
    </header>
  );
}

/* ---------- Metadata card ---------- */

function MetaRow({label, children}) {
  return (
    <div className={styles.metaRow}>
      <dt>{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

function MetadataCard({data}) {
  const ttlHref = useBaseUrl(`/ontologies/${data.module}.ttl`);
  const external = EXTERNAL_SOURCES.find(([, ns]) => data.iri.startsWith(ns));
  const isClass = data.kind === 'class';
  const parents = data.parents || [];
  return (
    <section className={styles.card} aria-label={`${kindLabel(data)} details`}>
      <dl className={styles.meta}>
        <MetaRow label="IRI">
          <span className={styles.iriRow}>
            <code className={styles.iri}>{data.iri}</code>
            <CopyButton value={data.iri} label="Copy IRI" />
          </span>
        </MetaRow>
        {parents.length > 0 ? (
          <MetaRow label={parentLabel(isClass, parents.length)}>
            <RefList refs={parents} />
          </MetaRow>
        ) : null}
        {!isClass && data.inverse_of && data.inverse_of.length > 0 ? (
          <MetaRow label="Inverse of">
            <RefList refs={data.inverse_of} />
          </MetaRow>
        ) : null}
        {!isClass && data.characteristics && data.characteristics.length > 0 ? (
          <MetaRow label="Characteristics">{data.characteristics.map(upperFirst).join(', ')}</MetaRow>
        ) : null}
        <MetaRow label="Module">
          <span className={styles.module}>{data.module}</span>
          <span className={styles.muted}> · </span>
          <Link to={`/${data.ontology}`}>{data.ontology_title}</Link>
        </MetaRow>
      </dl>
      <div className={styles.actions}>
        {external ? (
          <a className={styles.action} href={data.iri} target="_blank" rel="noopener noreferrer">
            <ExternalLink />
            View on {external[0]}
          </a>
        ) : null}
        <a className={styles.action} href={ttlHref} download>
          <Download />
          Download .ttl
        </a>
        {data.source_url ? (
          <a className={styles.action} href={data.source_url} target="_blank" rel="noopener noreferrer">
            <FileCode />
            View source
          </a>
        ) : null}
      </div>
    </section>
  );
}

/* ---------- Sections ---------- */

function Section({id, title, children}) {
  return (
    <section className={styles.section} aria-labelledby={id}>
      <Heading as="h2" id={id}>
        {title}
      </Heading>
      {children}
    </section>
  );
}

function SubHeading({id, children}) {
  return (
    <Heading as="h3" id={id} className={styles.subHeading}>
      {children}
    </Heading>
  );
}

function LinkGrid({refs}) {
  return (
    <ul className={styles.linkGrid}>
      {refs.map((r) => (
        <li key={refKey(r)}>
          <TermRef term={r} />
        </li>
      ))}
    </ul>
  );
}

/**
 * Inherited properties, one collapsed group per ancestor (closest first).
 * Groups are capped by the generator; the full list is on the ancestor's page.
 */
function InheritedGroups({data}) {
  return inheritedGroups(data).map(({owner, rows, total}) => {
    const tableRows = rows.map((row) => ({
      property: {label: row.label, url: row.url, iri: row.iri},
      domain: [{type: 'ref', ...owner}],
      range: row.range,
    }));
    const count = total || rows.length;
    return (
      <details key={refKey(owner)} className={styles.inheritGroup}>
        <summary>
          From {upperFirst(owner.label)} <span className={styles.count}>({count})</span>
        </summary>
        <p className={styles.inheritNote}>
          {count > rows.length ? `${rows.length} of ${count} properties declared on ` : 'Declared on '}
          <TermRef term={owner} />
          {count > rows.length ? ', where all of them are listed.' : '.'}
        </p>
        <PropertyTable
          rows={tableRows}
          idPrefix={`inherited-${refKey(owner).split(/[/#]/).pop()}`}
          caption={`Properties inherited from ${owner.label}`}
        />
      </details>
    );
  });
}

function NotesList({data}) {
  const sources = data.definition_sources || [];
  return (
    <dl className={styles.notes}>
      {(data.scope_notes || []).map((note) => (
        <div key={`s-${note}`}>
          <dt>Scope note</dt>
          <dd>{note}</dd>
        </div>
      ))}
      {(data.comments || []).map((comment) => (
        <div key={`c-${comment}`}>
          <dt>Comment</dt>
          <dd>{comment}</dd>
        </div>
      ))}
      {sources.length > 0 ? (
        <div>
          <dt>{sources.length > 1 ? 'Definition sources' : 'Definition source'}</dt>
          {sources.map((source) => (
            <dd key={source} className={styles.source}>
              {isUrl(source) ? (
                <a href={source} target="_blank" rel="noopener noreferrer">
                  {source}
                </a>
              ) : (
                source
              )}
            </dd>
          ))}
        </div>
      ) : null}
    </dl>
  );
}

/**
 * Page body of a class or property page, fed by the generator's per-term
 * JSON (`site/src/data/ontology/{ontology}/{slug}.json`).
 *
 * Slots (see README.md):
 * - `renderHierarchy({data, fallback})`: content of the "Hierarchy" section.
 *   Defaults to the static `<HierarchyList>`; #9 plugs `<OntologyGraph>` here.
 * - `relatedDocs`: `[{title, href, description?}]` docs.naas.ai pages that use
 *   the term, shown under "Related" (#16). Hidden when empty.
 */
export default function OntologyClass({data, renderHierarchy, relatedDocs = []}) {
  const sections = sectionsFor(data, {relatedDocs});
  const has = (id) => sections.some((s) => s.id === id);
  const title = upperFirst(data.label);
  const isClass = data.kind === 'class';
  const {turtle, sparql} = examplesFor(data);
  const fallback = <HierarchyList data={data} />;
  const direct = directProperties(data);

  return (
    <div className={styles.term}>
      <Header data={data} title={title} />
      <MetadataCard data={data} />

      {has('hierarchy') ? (
        <Section id="hierarchy" title="Hierarchy">
          <div className={styles.hierarchySlot} data-slot="hierarchy">
            {renderHierarchy ? renderHierarchy({data, fallback}) : fallback}
          </div>
        </Section>
      ) : null}

      {has('properties') ? (
        <Section id="properties" title="Properties">
          {has('declared-properties') ? (
            <>
              <SubHeading id="declared-properties">Declared on this class</SubHeading>
              <PropertyTable rows={direct} idPrefix="declared" caption={`Properties declared on ${data.label}`} />
            </>
          ) : null}
          {has('inherited-properties') ? (
            <>
              <SubHeading id="inherited-properties">Inherited properties</SubHeading>
              <InheritedGroups data={data} />
            </>
          ) : null}
          {has('range-of') ? (
            <>
              <SubHeading id="range-of">Used as the range of</SubHeading>
              <LinkGrid refs={data.range_of} />
              {data.range_of_total > data.range_of.length ? (
                <p className={styles.more}>And {data.range_of_total - data.range_of.length} more.</p>
              ) : null}
            </>
          ) : null}
        </Section>
      ) : null}

      {has('domain-range') ? (
        <Section id="domain-range" title="Domain and range">
          <div className={styles.signature}>
            <dl>
              <dt>Domain</dt>
              <dd>{data.domain.length ? <ExprList exprs={data.domain} /> : <span className={styles.muted}>any</span>}</dd>
            </dl>
            <span aria-hidden="true" className={styles.signatureArrow}>
              →
            </span>
            <dl>
              <dt>Range</dt>
              <dd>{data.range.length ? <ExprList exprs={data.range} /> : <span className={styles.muted}>any</span>}</dd>
            </dl>
          </div>
        </Section>
      ) : null}

      {has('axioms') ? (
        <Section id="axioms" title="Logical axioms">
          {has('equivalent-to') ? (
            <>
              <SubHeading id="equivalent-to">Equivalent to</SubHeading>
              <ul className={styles.axioms}>
                {data.equivalent_to.map((e) => (
                  <li key={JSON.stringify(e)}>
                    <Expr expr={e} />
                  </li>
                ))}
              </ul>
            </>
          ) : null}
          {has('restrictions') ? (
            <>
              <SubHeading id="restrictions">Restrictions</SubHeading>
              <p className={styles.sectionLead}>Every {data.label} is a subclass of:</p>
              <ul className={styles.axioms}>
                {data.restrictions.map((e) => (
                  <li key={JSON.stringify(e)}>
                    <Expr expr={e} />
                  </li>
                ))}
              </ul>
            </>
          ) : null}
          {has('disjoint-with') ? (
            <>
              <SubHeading id="disjoint-with">Disjoint with</SubHeading>
              <LinkGrid refs={data.disjoint_with} />
            </>
          ) : null}
        </Section>
      ) : null}

      {has('notes') ? (
        <Section id="notes" title="Notes">
          <NotesList data={data} />
        </Section>
      ) : null}

      <Section id="examples" title="Examples">
        {data.examples && data.examples.length > 0 ? (
          <ul className={styles.usageExamples}>
            {data.examples.map((e) => (
              <li key={e}>{e}</li>
            ))}
          </ul>
        ) : null}
        <CodeBlock language="turtle" title="Turtle">
          {turtle}
        </CodeBlock>
        <CodeBlock language="sparql" title="SPARQL">
          {sparql}
        </CodeBlock>
      </Section>

      {has('related') ? (
        <Section id="related" title="Related">
          {has('siblings') ? (
            <>
              <SubHeading id="siblings">{isClass ? 'Sibling classes' : 'Sibling properties'}</SubHeading>
              <LinkGrid refs={data.siblings} />
              {data.siblings_total > data.siblings.length ? (
                <p className={styles.more}>
                  And {data.siblings_total - data.siblings.length} more under{' '}
                  <TermRef term={data.primary_parent} />.
                </p>
              ) : null}
            </>
          ) : null}
          {has('docs-naas-ai') ? (
            <div data-slot="related-docs">
              <SubHeading id="docs-naas-ai">On docs.naas.ai</SubHeading>
              <ul className={styles.docLinks}>
                {relatedDocs.map((doc) => (
                  <li key={doc.href}>
                    <a href={doc.href}>{doc.title}</a>
                    {doc.description ? <span className={styles.muted}> · {doc.description}</span> : null}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </Section>
      ) : null}
    </div>
  );
}
