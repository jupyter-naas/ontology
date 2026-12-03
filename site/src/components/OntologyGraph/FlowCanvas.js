// The React Flow canvas. This module, @xyflow/react, dagre and the React Flow
// CSS form the lazy chunk loaded by index.js.
import React, {memo, useEffect, useMemo, useRef, useState} from 'react';
import clsx from 'clsx';
import {
  Background,
  BaseEdge,
  EdgeLabelRenderer,
  Controls,
  Handle,
  MarkerType,
  MiniMap,
  NodeToolbar,
  Position,
  ReactFlow,
  useReactFlow,
  useStore,
} from '@xyflow/react';
import '@xyflow/react/dist/base.css';
import Link from '@docusaurus/Link';
import {useColorMode} from '@docusaurus/theme-common';
import {ONTOLOGIES} from './model';
import {layoutGraph} from './layout';
import styles from './styles.module.css';

const LARGE = 20; // nodes: from here on, show the minimap and the controls
const MARGIN = 240; // pan limit around the graph (px)
const FIT = {padding: 0.08, maxZoom: 1, minZoom: 0.1};

const OntologyNode = memo(function OntologyNode({data, targetPosition, sourcePosition}) {
  const [hover, setHover] = useState(false);
  const ontology = data.ontology && ONTOLOGIES[data.ontology];
  const tone = data.tone ?? data.ontology ?? 'neutral';
  const showBadge = ontology && data.badge !== false;
  const body = (
    <>
      {showBadge && (
        <span className={styles.badge} title={ontology.name}>
          {ontology.badge}
        </span>
      )}
      <span className={styles.label}>{data.label}</span>
      {data.details?.map((line) => (
        <span key={line} className={styles.details}>
          {line}
        </span>
      ))}
    </>
  );
  const common = {
    className: clsx(
      styles.node,
      styles[`tone-${tone}`],
      data.role === 'focus' && styles.focus,
      data.role === 'more' && styles.more,
      'nopan',
    ),
    onMouseEnter: () => setHover(true),
    onMouseLeave: () => setHover(false),
  };
  return (
    <>
      <Handle type="target" position={targetPosition} isConnectable={false} className={styles.handle} />
      {data.url ? (
        // Not in the tab order: keyboard and screen reader users get the same
        // links in the static list (index.js), which shows up on focus.
        <Link to={data.url} {...common} tabIndex={-1}>
          {body}
        </Link>
      ) : (
        <div {...common}>{body}</div>
      )}
      <Handle type="source" position={sourcePosition} isConnectable={false} className={styles.handle} />
      {data.description && (
        <NodeToolbar isVisible={hover} position={Position.Bottom} offset={8}>
          <div className={styles.tooltip} role="tooltip">
            {data.description}
          </div>
        </NodeToolbar>
      )}
    </>
  );
});

const ClusterNode = memo(function ClusterNode({data, targetPosition, sourcePosition}) {
  return (
    <div className={styles.cluster}>
      <Handle type="target" position={targetPosition} isConnectable={false} className={styles.handle} />
      <span className={styles.clusterLabel}>{data.label}</span>
      <Handle type="source" position={sourcePosition} isConnectable={false} className={styles.handle} />
    </div>
  );
});

const nodeTypes = {ontology: OntologyNode, cluster: ClusterNode};

/** SVG path through the dagre route points, with rounded bends. */
function routePath(points) {
  if (points.length < 3) {
    const [a, b] = points;
    return `M${a.x},${a.y}L${b.x},${b.y}`;
  }
  let d = `M${points[0].x},${points[0].y}`;
  for (let i = 1; i < points.length - 1; i += 1) {
    const p = points[i];
    const n = points[i + 1];
    d += `Q${p.x},${p.y} ${(p.x + n.x) / 2},${(p.y + n.y) / 2}`;
  }
  const last = points[points.length - 1];
  return `${d}L${last.x},${last.y}`;
}

const RoutedEdge = memo(function RoutedEdge({id, data, markerEnd, sourceX, sourceY, targetX, targetY}) {
  const points = data?.points?.length >= 2 ? data.points : [{x: sourceX, y: sourceY}, {x: targetX, y: targetY}];
  return (
    <>
      <BaseEdge id={id} path={routePath(points)} markerEnd={markerEnd} />
      {data?.label && (
        <EdgeLabelRenderer>
          <div
            className={styles.edgeLabel}
            style={{transform: `translate(-50%, -50%) translate(${data.labelX}px, ${data.labelY}px)`}}>
            {data.label}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
});

const edgeTypes = {routed: RoutedEdge};

/** Keeps the graph centered: React Flow fits the view on load (`fitView`);
 * this fits it again whenever the container size or the layout changes. */
function AutoFit({width, height, layoutKey}) {
  const {fitView} = useReactFlow();
  const first = useRef(true);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return undefined;
    }
    const id = requestAnimationFrame(() => fitView(FIT));
    return () => cancelAnimationFrame(id);
  }, [width, height, layoutKey, fitView]);
  return null;
}

/** The minimap only helps once the reader has zoomed into a large diagram. */
function ZoomedMiniMap({fitZoom}) {
  const zoom = useStore((s) => s.transform[2]);
  if (zoom < fitZoom * 1.25) return null;
  return (
    <MiniMap
      pannable
      zoomable
      position="top-right"
      className={styles.minimap}
      nodeClassName={(n) => (n.type === 'cluster' ? styles.minimapCluster : styles.minimapNode)}
    />
  );
}

function useSize(ref) {
  const [size, setSize] = useState({width: 0, height: 0});
  useEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    const read = () => setSize({width: el.clientWidth, height: el.clientHeight});
    read();
    const observer = new ResizeObserver(read);
    observer.observe(el);
    return () => observer.disconnect();
  }, [ref]);
  return size;
}

function useCoarsePointer() {
  const [coarse, setCoarse] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia('(pointer: coarse)');
    setCoarse(mq.matches);
    const on = (e) => setCoarse(e.matches);
    mq.addEventListener?.('change', on);
    return () => mq.removeEventListener?.('change', on);
  }, []);
  return coarse;
}

/**
 * @param graph   normalized graph (model.js)
 * @param onReady called once React Flow is initialized
 * @param onHeight called with the frame height that shows the whole graph at
 *                 the zoom imposed by the width (never above 1)
 */
export default function FlowCanvas({graph, title, onReady, onHeight}) {
  const ref = useRef(null);
  const {width, height} = useSize(ref);
  const coarse = useCoarsePointer();
  const {colorMode} = useColorMode();
  const {nodes, edges, extent, bounds, layoutKey} = useMemo(() => {
    const out = layoutGraph(graph, width || 640);
    const horizontal = out.direction === 'LR';
    const target = horizontal ? Position.Left : Position.Top;
    const source = horizontal ? Position.Right : Position.Bottom;
    const positioned = out.nodes.map((n) => ({...n, targetPosition: target, sourcePosition: source}));
    let x1 = Infinity, y1 = Infinity, x2 = -Infinity, y2 = -Infinity;
    const abs = new Map();
    for (const n of positioned) {
      const p = n.parentId ? abs.get(n.parentId) : {x: 0, y: 0};
      const x = p.x + n.position.x;
      const y = p.y + n.position.y;
      abs.set(n.id, {x, y});
      x1 = Math.min(x1, x);
      y1 = Math.min(y1, y);
      x2 = Math.max(x2, x + n.width);
      y2 = Math.max(y2, y + n.height);
    }
    return {
      nodes: positioned,
      edges: out.edges.map((e) => ({
        ...e,
        markerEnd: {type: MarkerType.ArrowClosed, width: 16, height: 16, color: 'hsl(var(--muted-foreground))'},
      })),
      bounds: {width: x2 - x1, height: y2 - y1},
      extent: [
        [x1 - MARGIN, y1 - MARGIN],
        [x2 + MARGIN, y2 + MARGIN],
      ],
      // Column count of the subclass box changes the layout, not just its scale.
      layoutKey: out.nodes.map((n) => `${n.id}:${n.position.x}`).join('|'),
    };
  }, [graph, width]);

  // Height that fits the whole graph at the width-imposed zoom.
  const pad = 1 + 2 * FIT.padding;
  const widthZoom = width ? Math.min(1, width / (bounds.width * pad)) : 1;
  const wanted = Math.ceil(bounds.height * pad * widthZoom);
  useEffect(() => {
    if (width) onHeight?.(wanted);
  }, [width, wanted, onHeight]);

  // The canvas is aria-hidden (the static list in index.js is the accessible
  // version), so nothing in it may take keyboard focus. React Flow's zoom
  // controls and attribution link are focusable by default: take them out of
  // the tab order, including when React Flow re-renders them.
  useEffect(() => {
    const el = ref.current;
    if (!el || typeof MutationObserver === 'undefined') return undefined;
    const unfocus = () => {
      for (const n of el.querySelectorAll('a[href], button, [tabindex]')) {
        if (n.getAttribute('tabindex') !== '-1') n.setAttribute('tabindex', '-1');
      }
    };
    unfocus();
    const observer = new MutationObserver(unfocus);
    observer.observe(el, {childList: true, subtree: true, attributes: true, attributeFilter: ['tabindex']});
    return () => observer.disconnect();
  }, []);

  const fitZoom = Math.min(widthZoom, height ? height / (bounds.height * pad) : 1);
  // Large diagram: many nodes, or too small to read once fitted.
  const large = graph.nodes.length >= LARGE || fitZoom < 0.7;

  return (
    <div ref={ref} className={styles.canvas} aria-hidden="true">
      {width > 0 && (
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          edgeTypes={edgeTypes}
          colorMode={colorMode}
          fitView
          fitViewOptions={FIT}
          minZoom={0.1}
          maxZoom={2}
          translateExtent={extent}
          nodesDraggable={false}
          nodesConnectable={false}
          nodesFocusable={false}
          edgesFocusable={false}
          elementsSelectable={false}
          zoomOnScroll={false}
          zoomOnDoubleClick={false}
          panOnScroll={false}
          preventScrolling={false}
          panOnDrag={!coarse}
          zoomOnPinch
          onInit={onReady}
          aria-label={title}>
          <AutoFit width={width} height={height} layoutKey={layoutKey} />
          <Background gap={24} size={1} className={styles.background} />
          {large && <Controls showInteractive={false} position="bottom-left" className={styles.controls} />}
          {large && !coarse && <ZoomedMiniMap fitZoom={fitZoom} />}
        </ReactFlow>
      )}
    </div>
  );
}
