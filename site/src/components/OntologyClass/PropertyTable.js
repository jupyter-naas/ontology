import React, {useState} from 'react';
import clsx from 'clsx';
import {ExprList, RefList, TermRef} from './Expr';
import {ChevronDown} from './Icons';
import {refKey} from './sections';
import styles from './styles.module.css';

function hasDetails(row) {
  return Boolean(
    row.definition || (row.inverse_of && row.inverse_of.length) || (row.examples && row.examples.length),
  );
}

function rowId(prefix, row, index) {
  const tail = row.property.url ? row.property.url.split('/').pop() : String(index);
  return `${prefix}-${tail}`;
}

function PropertyRow({row, id}) {
  const [open, setOpen] = useState(false);
  const details = hasDetails(row);
  const domain = row.domain && row.domain.length ? row.domain : null;
  return (
    <tbody className={clsx(styles.propItem, open && styles.propItemOpen)}>
      <tr>
        <th scope="row" className={styles.propName}>
          <TermRef term={row.property} />
          {row.property_type ? <span className={styles.typeTag}>{row.property_type}</span> : null}
        </th>
        <td className={styles.propSignature}>
          <span className={styles.cellLabel}>Domain → Range</span>
          <span>
            {domain ? <ExprList exprs={domain} /> : <span className={styles.muted}>any</span>}
            <span className={styles.arrow} aria-hidden="true">
              {' → '}
            </span>
            <span className={styles.srOnly}> to </span>
            {typeof row.range === 'string' && row.range ? (
              row.range
            ) : row.range && row.range.length ? (
              <ExprList exprs={row.range} />
            ) : (
              <span className={styles.muted}>any</span>
            )}
          </span>
        </td>
        <td className={styles.propToggle}>
          {details ? (
            <button
              type="button"
              className={styles.toggleButton}
              aria-expanded={open}
              aria-controls={id}
              onClick={() => setOpen((v) => !v)}>
              <ChevronDown />
              <span className={styles.srOnly}>Details of {row.property.label}</span>
            </button>
          ) : null}
        </td>
      </tr>
      {details ? (
        <tr id={id} hidden={!open} className={styles.propDetails}>
          <td colSpan={3}>
            <dl>
              {row.definition ? (
                <>
                  <dt>Definition</dt>
                  <dd>{row.definition}</dd>
                </>
              ) : null}
              {row.inverse_of && row.inverse_of.length ? (
                <>
                  <dt>Inverse of</dt>
                  <dd>
                    <RefList refs={row.inverse_of} />
                  </dd>
                </>
              ) : null}
              {row.examples && row.examples.length ? (
                <>
                  <dt>{row.examples.length > 1 ? 'Examples' : 'Example'}</dt>
                  {row.examples.map((e) => (
                    <dd key={e}>{e}</dd>
                  ))}
                </>
              ) : null}
            </dl>
          </td>
        </tr>
      ) : null}
    </tbody>
  );
}

/**
 * Compact property table: Property · Domain → Range, with the definition,
 * inverse and examples in an expandable row. Becomes a list of cards at
 * ≤ 768px (styles.module.css).
 */
export default function PropertyTable({rows, idPrefix, caption}) {
  return (
    <div className={styles.propTableWrap}>
      <table className={styles.propTable}>
        <caption className={styles.srOnly}>{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Property</th>
            <th scope="col">Domain → Range</th>
            <th scope="col">
              <span className={styles.srOnly}>Details</span>
            </th>
          </tr>
        </thead>
        {rows.map((row, index) => {
          const id = rowId(idPrefix, row, index);
          return <PropertyRow key={refKey(row.property)} row={row} id={id} />;
        })}
      </table>
    </div>
  );
}
