import React from 'react';
import Link from '@docusaurus/Link';
import styles from './styles.module.css';

/**
 * A reference to a term (`Ref` in generator/README.md). Terms with a page
 * link to it; other IRIs are plain text with the IRI as a tooltip. IRIs are
 * never links (ADR 0001, D7).
 */
export function TermRef({term}) {
  if (!term) return null;
  if (term.url) {
    return <Link to={term.url}>{term.label}</Link>;
  }
  return (
    <span className={styles.extRef} title={term.iri}>
      {term.label}
    </span>
  );
}

function Kw({children}) {
  return <em className={styles.kw}>{children}</em>;
}

function joinNodes(nodes, separator) {
  return nodes.map((node, index) => (
    // eslint-disable-next-line react/no-array-index-key
    <React.Fragment key={index}>
      {index > 0 ? separator : null}
      {node}
    </React.Fragment>
  ));
}

/**
 * Readable rendering of an OWL expression (`Expr` in generator/README.md):
 * `A or B`, `p some C`, `p min 1 C`, ... Mirrors the Manchester-like syntax
 * the generator used before #8.
 */
export function Expr({expr, nested = false}) {
  if (!expr) return null;
  const wrap = (node) => (nested ? <>({node})</> : node);
  switch (expr.type) {
    case 'ref':
      return <TermRef term={expr} />;
    case 'literal':
      return <code>{expr.value}</code>;
    case 'or':
    case 'and': {
      const parts = joinNodes(
        expr.operands.map((o) => <Expr expr={o} nested />),
        <>
          {' '}
          <Kw>{expr.type}</Kw>{' '}
        </>,
      );
      return nested && expr.operands.length > 1 ? <>({parts})</> : <>{parts}</>;
    }
    case 'not':
      return (
        <>
          <Kw>not</Kw> <Expr expr={expr.operand} nested />
        </>
      );
    case 'one_of':
      return (
        <>
          <Kw>one of</Kw> (
          {joinNodes(
            expr.members.map((m) => <Expr expr={m} nested />),
            ', ',
          )}
          )
        </>
      );
    case 'inverse':
      return (
        <>
          <Kw>inverse</Kw> <Expr expr={expr.property} nested />
        </>
      );
    case 'some':
    case 'only':
    case 'value':
      return wrap(
        <>
          <Expr expr={expr.property} nested /> <Kw>{expr.type}</Kw>{' '}
          <Expr expr={expr.filler} nested />
        </>,
      );
    case 'self':
      return (
        <>
          <Expr expr={expr.property} nested /> <Kw>Self</Kw>
        </>
      );
    case 'min':
    case 'max':
    case 'exactly':
      return wrap(
        <>
          <Expr expr={expr.property} nested /> <Kw>{expr.type}</Kw>{' '}
          {expr.cardinality}
          {expr.filler ? (
            <>
              {' '}
              <Expr expr={expr.filler} nested />
            </>
          ) : null}
        </>,
      );
    case 'datatype_restriction':
      return (
        <>
          <Expr expr={expr.datatype} nested />[
          {expr.facets
            .map((f) => `${f.facet.split(/[#/]/).pop()} ${f.value}`)
            .join(', ')}
          ]
        </>
      );
    default:
      return <span className={styles.muted}>(unsupported expression)</span>;
  }
}

/** Several expressions, separated by commas. */
export function ExprList({exprs}) {
  if (!exprs || exprs.length === 0) return null;
  return <>{joinNodes(exprs.map((e) => <Expr expr={e} />), ', ')}</>;
}

/** Inline list of term links, separated by commas. */
export function RefList({refs}) {
  if (!refs || refs.length === 0) return null;
  return <>{joinNodes(refs.map((r) => <TermRef term={r} />), ', ')}</>;
}

export function upperFirst(text) {
  return text ? text.charAt(0).toUpperCase() + text.slice(1) : text;
}
