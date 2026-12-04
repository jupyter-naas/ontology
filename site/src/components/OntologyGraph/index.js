import React, {Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState} from 'react';
import clsx from 'clsx';
import BrowserOnly from '@docusaurus/BrowserOnly';
import StaticGraph from './StaticGraph';
import {estimateHeight, normalize} from './model';
import styles from './styles.module.css';

// React Flow, the layout engine and their CSS live in this chunk. It is only
// requested once a diagram is on screen *and* the main thread is idle (see
// useMountWhenVisibleAndIdle), so the page loads, paints and becomes
// interactive with the static equivalent first. Readers who never scroll to a
// diagram never download it.
const FlowCanvas = lazy(() => import('./FlowCanvas'));

const MIN_HEIGHT = 160;
const MAX_HEIGHT = 900;
// A diagram that never reports ready (error, very large graph) doesn't hold
// the queue longer than this.
const QUEUE_RELEASE_MS = 4000;

function whenIdle(callback) {
  if (typeof window.requestIdleCallback === 'function') {
    const id = window.requestIdleCallback(callback, {timeout: 5000});
    return () => window.cancelIdleCallback(id);
  }
  const id = window.setTimeout(callback, 200);
  return () => window.clearTimeout(id);
}

// Diagrams mount one at a time: the next one waits until the previous one is
// ready and the main thread is idle again, so a page with several diagrams
// on screen never lays them all out in one long task.
const queue = [];
let busy = false;
let cancelIdle = null;

function next() {
  if (busy || cancelIdle || queue.length === 0) return;
  cancelIdle = whenIdle(() => {
    cancelIdle = null;
    const job = queue.shift();
    if (!job) return;
    busy = true;
    let released = false;
    const timer = window.setTimeout(() => release(), QUEUE_RELEASE_MS);
    function release() {
      if (released) return;
      released = true;
      window.clearTimeout(timer);
      busy = false;
      next();
    }
    job(release);
  });
}

function enqueue(job) {
  queue.push(job);
  next();
  return () => {
    const index = queue.indexOf(job);
    if (index !== -1) queue.splice(index, 1);
  };
}

/**
 * True once the element has been visible in the viewport and its turn in the
 * idle queue has come. Call the returned `release` when the diagram is ready.
 */
function useMountWhenVisibleAndIdle(ref) {
  const [mount, setMount] = useState(false);
  const releaseRef = useRef(null);
  const release = useCallback(() => {
    releaseRef.current?.();
    releaseRef.current = null;
  }, []);

  useEffect(() => {
    const el = ref.current;
    if (!el || mount) return undefined;
    let cancel = null;
    const start = () => {
      cancel = enqueue((done) => {
        releaseRef.current = done;
        setMount(true);
      });
    };
    if (typeof IntersectionObserver === 'undefined') {
      start();
      return () => cancel?.();
    }
    const observer = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) {
        observer.disconnect();
        start();
      }
    });
    observer.observe(el);
    return () => {
      observer.disconnect();
      cancel?.();
    };
  }, [ref, mount]);

  // Unmounted before ready (route change): let the next diagram go.
  useEffect(() => release, [release]);

  return [mount, release];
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
  const [mount, release] = useMountWhenVisibleAndIdle(ref);
  const [ready, setReady] = useState(false);
  const onReady = useCallback(() => {
    setReady(true);
    release();
  }, [release]);
  const estimated = height ?? estimateHeight(graph);
  // Once laid out, the canvas reports the height that shows the whole graph.
  // The frame only takes it while it is entirely below the viewport: resizing
  // a frame the reader can see (or that sits above what they are reading)
  // would move the page under them. Otherwise the canvas fits the graph into
  // the estimated height.
  const [fitted, setFitted] = useState(null);
  const onHeight = useCallback((h) => {
    const el = ref.current;
    if (!el || el.getBoundingClientRect().top < window.innerHeight) return;
    setFitted(Math.max(MIN_HEIGHT, Math.min(h, Math.round(window.innerHeight * 0.85), MAX_HEIGHT)));
  }, []);
  const canvasHeight = height ?? (ready && fitted ? fitted : estimated);
  // layout="fixed": the panel of the clicked node goes under the frame.
  const [panelSlot, setPanelSlot] = useState(null);

  return (
    <figure className={clsx(styles.figure, className)} aria-label={title}>
      <div
        ref={ref}
        className={clsx(styles.frame, ready && styles.frameReady)}
        style={{'--graph-height': `${canvasHeight}px`}}>
        <div className={ready ? styles.srOnly : styles.staticFrame}>
          <StaticGraph graph={graph} title={title} />
        </div>
        {mount && (
          <BrowserOnly>
            {() => (
              <Suspense fallback={null}>
                <FlowCanvas
                  graph={graph}
                  title={title}
                  onReady={onReady}
                  onHeight={onHeight}
                  panelSlot={panelSlot}
                />
              </Suspense>
            )}
          </BrowserOnly>
        )}
      </div>
      {graph.fixed && <div ref={setPanelSlot} />}
    </figure>
  );
}
