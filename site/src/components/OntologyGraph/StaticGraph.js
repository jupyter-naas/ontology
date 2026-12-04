import React from 'react';
import Link from '@docusaurus/Link';
import {ONTOLOGIES, toTree} from './model';
import styles from './styles.module.css';

function NodeLabel({node}) {
  const text = node.details?.length ? `${node.label} (${node.details.join('; ')})` : node.label;
  const ontology = node.ontology && ONTOLOGIES[node.ontology];
  const label = node.url ? <Link to={node.url}>{text}</Link> : <span>{text}</span>;
  return (
    <>
      {node.role === 'focus' ? <strong>{label}</strong> : label}
      {ontology && node.badge !== false ? ` (${ontology.badge})` : null}
    </>
  );
}

function Branch({items}) {
  return (
    <ul>
      {items.map((item, i) => (
        <li key={`${item.node.id}-${i}`}>
          {item.edge?.label ? <em>{item.edge.label}: </em> : null}
          <NodeLabel node={item.node} />
          {item.children.length > 0 && <Branch items={item.children} />}
        </li>
      ))}
    </ul>
  );
}

/**
 * Static HTML equivalent of a diagram, rendered at build time: a nested list
 * of nodes, following the edges, with links. It is what crawlers, screen
 * readers and readers without JavaScript get.
 */
export default function StaticGraph({graph, title}) {
  const groups = new Map(graph.groups.map((g) => [g.id, g.label]));
  const grouped = graph.nodes.filter((n) => n.group && groups.has(n.group));
  return (
    <div className={styles.staticGraph}>
      {title && <p className={styles.staticTitle}>{title}</p>}
      <Branch items={toTree(graph)} />
      {grouped.length > 0 && (
        <>
          <p className={styles.staticTitle}>Groups</p>
          <ul>
            {graph.groups.map((g) => (
              <li key={g.id}>
                {g.label}:{' '}
                {graph.nodes
                  .filter((n) => n.group === g.id)
                  .map((n) => n.label)
                  .join(', ')}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
