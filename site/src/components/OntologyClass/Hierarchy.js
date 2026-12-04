import React from 'react';
import {TermRef, RefList, upperFirst} from './Expr';
import {refKey} from './sections';
import styles from './styles.module.css';

/**
 * Static hierarchy: the primary-parent chain down to this term, then its
 * direct subclasses (or subproperties), as nested lists with links. Rendered
 * at build time, so crawlers and screen readers get every link.
 *
 * This is the default content of the hierarchy slot of `<OntologyClass>`.
 * #9 (`<OntologyGraph>`) renders its diagram in that slot and can keep this
 * list as its static equivalent (see README.md).
 */
export default function HierarchyList({data}) {
  const chain = data.breadcrumb || [];
  const children = data.children || [];
  const total = data.children_total || children.length;
  const otherParents = (data.parents || []).filter(
    (p) => !data.primary_parent || refKey(p) !== refKey(data.primary_parent),
  );
  const childWord = data.kind === 'class' ? 'subclass' : 'subproperty';
  const childPlural = data.kind === 'class' ? 'subclasses' : 'subproperties';

  const self = (
    <li className={styles.treeSelf}>
      <span aria-current="page">{upperFirst(data.label)}</span>
      {children.length > 0 ? (
        <>
          <span className={styles.treeCount}>
            {total} direct {total === 1 ? childWord : childPlural}
          </span>
          <ul className={children.length > 12 ? styles.treeColumns : undefined}>
            {children.map((child) => (
              <li key={refKey(child)}>
                <TermRef term={child} />
              </li>
            ))}
            {total > children.length ? (
              <li className={styles.treeMore}>
                and {total - children.length} more (see the sidebar)
              </li>
            ) : null}
          </ul>
        </>
      ) : null}
    </li>
  );

  // Nest from the innermost ancestor outwards.
  const tree = chain.reduceRight(
    (inner, ancestor) => (
      <li key={refKey(ancestor)}>
        <TermRef term={ancestor} />
        <ul>{inner}</ul>
      </li>
    ),
    self,
  );

  return (
    <div className={styles.hierarchy}>
      <ul className={styles.tree}>{tree}</ul>
      {otherParents.length > 0 ? (
        <p className={styles.alsoParents}>
          Also a direct {childWord} of <RefList refs={otherParents} />.
        </p>
      ) : null}
    </div>
  );
}
