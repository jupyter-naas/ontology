import React from 'react';
import clsx from 'clsx';
import Link from '@docusaurus/Link';
import styles from './styles.module.css';

// Same badges and tones as OntologyGraph (see its README).
const BADGES = {bfo: 'BFO', cco: 'CCO', abi: 'ABI', applications: 'App'};

/**
 * Stacked ontology levels, from the most general (top) to the most specific
 * (bottom). Plain HTML and CSS, rendered at build time: no JavaScript, no
 * React Flow.
 *
 *   <OntologyLayers
 *     title="…"
 *     layers={[{level: 'Top-Level', levelUrl: '/ontology-essentials/top-level', ontology: 'bfo',
 *               url: '/bfo', label: 'BFO', description: '…', details: ['bfo-core.ttl']}]}
 *   />
 */
export default function OntologyLayers({layers, title, top = 'General', bottom = 'Specific', className}) {
  return (
    <figure className={clsx(styles.figure, className)} aria-label={title}>
      <div className={styles.axis} aria-hidden="true">
        <span className={styles.axisLabel}>{top}</span>
        <span className={styles.axisLine} />
        <span className={styles.axisLabel}>{bottom}</span>
      </div>
      <ol className={styles.stack}>
        {layers.map((layer, i) => (
          <li key={layer.level} className={clsx(styles.layer, styles[`tone-${layer.ontology}`])}>
            <div className={styles.level}>
              <span className={styles.index}>{i + 1}</span>
              {layer.levelUrl ? (
                <Link className={styles.levelName} to={layer.levelUrl}>
                  {layer.level}
                </Link>
              ) : (
                <span className={styles.levelName}>{layer.level}</span>
              )}
            </div>
            <div className={styles.body}>
              <div className={styles.head}>
                {BADGES[layer.ontology] && <span className={styles.badge}>{BADGES[layer.ontology]}</span>}
                {layer.url ? (
                  <Link className={styles.name} to={layer.url}>
                    {layer.label}
                  </Link>
                ) : (
                  <span className={styles.name}>{layer.label}</span>
                )}
              </div>
              {layer.description && <p className={styles.description}>{layer.description}</p>}
              {layer.details?.length > 0 && (
                <ul className={styles.details} aria-label="Files">
                  {layer.details.map((d) => (
                    <li key={d} className={styles.file}>
                      {d}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </li>
        ))}
      </ol>
      {title && <figcaption className={styles.caption}>{title}</figcaption>}
    </figure>
  );
}
