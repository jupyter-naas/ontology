import React, {Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState} from 'react';
import clsx from 'clsx';
import BrowserOnly from '@docusaurus/BrowserOnly';
import StaticGraph from './StaticGraph';
import {estimateHeight, normalize} from './model';
import styles from './styles.module.css';

// React Flow, the layout engine and their CSS live in this chunk. It is only
// requested when a diagram comes near the viewport, so pages without diagrams
// (and readers who never scroll to one) don't download it.
const FlowCanvas = lazy(() => import('./FlowCanvas'));

const MIN_HEIGHT = 160;
const MAX_HEIGHT = 900;

function useNearViewport(ref) {
  const [near, setNear] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el || near) return undefined;
    if (typeof IntersectionObserver === 'undefined') {
      setNear(true);
      return undefined;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          setNear(true);
          observer.disconnect();
        }
      },
      {rootMargin: '300px 0px'},
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, [ref, near]);
  return near;
}

/**
 * Ontology diagram (React Flow), with a static HTML equivalent.
 *
 *   <OntologyGraph data={json} />                      // generator output or a hand-written object
 *   <OntologyGraph nodes={[…]} edges={['a -> b']} groups={[…]} direction="TB" />
 *
 * See README.md in this folder for the data format and the conventions.
 */
export default function OntologyGraph({data, nodes, edges, groups, direction, layout, title, height, className}) {
  const graph = useMemo(
    () => normalize({data, nodes, edges, groups, direction, layout}),
    [data, nodes, edges, groups, direction, layout],
  );
  const ref = useRef(null);
  const near = useNearViewport(ref);
  const [ready, setReady] = useState(false);
  const onReady = useCallback(() => setReady(true), []);
  const estimated = height ?? estimateHeight(graph);
  // Once laid out, the canvas reports the height that shows the whole graph.
  const [fitted, setFitted] = useState(null);
  const onHeight = useCallback(
    (h) => setFitted(Math.max(MIN_HEIGHT, Math.min(h, Math.round(window.innerHeight * 0.85), MAX_HEIGHT))),
    [],
  );
  const canvasHeight = height ?? (ready && fitted ? fitted : estimated);

  return (
    <figure className={clsx(styles.figure, className)} aria-label={title}>
      <div
        ref={ref}
        className={clsx(styles.frame, ready && styles.frameReady)}
        style={{'--graph-height': `${canvasHeight}px`}}>
        <div className={ready ? styles.srOnly : styles.staticFrame}>
          <StaticGraph graph={graph} title={title} />
        </div>
        {near && (
          <BrowserOnly>
            {() => (
              <Suspense fallback={null}>
                <FlowCanvas graph={graph} title={title} onReady={onReady} onHeight={onHeight} />
              </Suspense>
            )}
          </BrowserOnly>
        )}
      </div>
    </figure>
  );
}
