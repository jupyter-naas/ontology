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
  getSmoothStepPath,
  Position,
  ReactFlow,
  useReactFlow,
  useStore,
} from '@xyflow/react';
import '@xyflow/react/dist/base.css';
import {createPortal} from 'react-dom';
import Link from '@docusaurus/Link';
import {useColorMode} from '@docusaurus/theme-common';
import {ONTOLOGIES} from './model';
import {layoutGraph} from './layout';
import styles from './styles.module.css';

const LARGE = 20; // nodes: from here on, show the minimap and the controls
const MARGIN = 240; // pan limit around the graph (px)
const FIT = {padding: 0.08, maxZoom: 1, minZoom: 0.1};
// No "React Flow" link in the corner of the diagrams (allowed by the MIT
// licence of @xyflow/react).
const PRO_OPTIONS = {hideAttribution: true};

const SIDES = {top: Position.Top, bottom: Position.Bottom, left: Position.Left, right: Position.Right};

/** layout="fixed": the ports its edges use, e.g. `s-bottom@0.8` (source, on
 * the bottom side, at 80% of its width). See layout.js. */
function PortHandles({ports}) {
  return ports.map(({id, kind, side, at}) => (
    <Handle
      key={id}
      id={id}
      type={kind === 's' ? 'source' : 'target'}
      position={SIDES[side]}
      isConnectable={false}
      className={styles.handle}
      style={side === 'top' || side === 'bottom' ? {left: `${at * 100}%`} : {top: `${at * 100}%`}}
    />
  ));
}

const OntologyNode = memo(function OntologyNode({data, targetPosition, sourcePosition}) {
  const [hover, setHover] = useState(false);
  const ontology = data.ontology && ONTOLOGIES[data.ontology];
  const tone = data.tone ?? data.ontology ?? 'neutral';
  const showBadge = ontology && data.badge !== false;
  // layout="fixed": a click focuses the node (FlowCanvas), the link to its
  // page is in the focus panel.
  const fixed = Boolean(data.ports);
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
      fixed && styles.focusable,
      'nopan',
    ),
    'data-dimmed': data.dimmed || undefined,
    'data-selected': data.selected || undefined,
    onMouseEnter: () => setHover(true),
    onMouseLeave: () => setHover(false),
  };
  return (
    <>
      {fixed ? (
        <PortHandles ports={data.ports} />
      ) : (
        <Handle type="target" position={targetPosition} isConnectable={false} className={styles.handle} />
      )}
      {data.url && !fixed ? (
        // Not in the tab order: keyboard and screen reader users get the same
        // links in the static list (index.js), which shows up on focus.
        <Link to={data.url} {...common} tabIndex={-1}>
          {body}
        </Link>
      ) : (
        <div {...common}>{body}</div>
      )}
      {!fixed && <Handle type="source" position={sourcePosition} isConnectable={false} className={styles.handle} />}
      {data.description && !fixed && (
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
    <div
      className={clsx(styles.cluster, data.tone && [styles.toned, styles[`tone-${data.tone}`]])}
      data-dimmed={data.dimmed || undefined}>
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

/** layout="fixed": rounded step between two sides. `offset` sets how far the
 * edge leaves the node before turning, `loopY` the absolute height of a loop
 * between two bottom sides (whatever the card heights), `turnY` the height of
 * the horizontal run of a bottom-to-top edge; `labelAt` [x, y] places the
 * label. */
const StepEdge = memo(function StepEdge({id, data, markerEnd, ...pos}) {
  // Between two bottom sides, React Flow runs the loop `offset` below the
  // lower of the two ends.
  const offset = data?.loopY != null ? data.loopY - Math.max(pos.sourceY, pos.targetY) : (data?.offset ?? 20);
  const [path, labelX, labelY] = getSmoothStepPath({...pos, borderRadius: 10, offset, centerY: data?.turnY});
  const [x, y] = data?.labelAt ?? [labelX, labelY];
  return (
    <>
      <BaseEdge id={id} path={path} markerEnd={markerEnd} />
      {data?.label && (
        <EdgeLabelRenderer>
          <div
            className={clsx(styles.edgeLabel, data.state && styles[`edgeLabel-${data.state}`])}
            style={{transform: `translate(-50%, -50%) translate(${x}px, ${y}px)`}}>
            {data.label}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
});

const edgeTypes = {routed: RoutedEdge, step: StepEdge};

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

// Focus zoom onto a node and its neighbours.
const FOCUS_FIT = {padding: 0.1, maxZoom: 1.2, duration: 400};

/** layout="fixed": the node a click focused (or the hovered one), its
 * neighbours and the edges between them. */
function useFocus(graph) {
  const [selected, setSelected] = useState(null);
  const [hovered, setHovered] = useState(null);
  const active = selected ?? hovered;
  const focus = useMemo(() => {
    if (!graph.fixed || !active) return null;
    const ids = new Set([active]);
    const edgeIds = new Set();
    for (const e of graph.edges) {
      if (e.source === active || e.target === active) {
        ids.add(e.source);
        ids.add(e.target);
        edgeIds.add(e.id);
      }
    }
    return {active, ids, edgeIds};
  }, [graph, active]);
  return {selected, setSelected, setHovered, focus};
}

/** Zooms onto the focused node and its neighbours, and back to the whole
 * graph when the focus is cleared. Hovering doesn't move the view. */
function FocusView({graph, selected}) {
  const {fitView} = useReactFlow();
  const first = useRef(true);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return undefined;
    }
    const ids = new Set(selected ? [selected] : []);
    for (const e of graph.edges) {
      if (e.source === selected) ids.add(e.target);
      if (e.target === selected) ids.add(e.source);
    }
    const id = requestAnimationFrame(() =>
      selected
        ? fitView({...FOCUS_FIT, nodes: [...ids].map((n) => ({id: n}))})
        : fitView({...FIT, duration: 400}),
    );
    return () => cancelAnimationFrame(id);
    // Not on width changes: AutoFit refits then.
  }, [graph, selected, fitView]);
  return null;
}

/** Panel of the focused node, as in the Nexus ontology view: its bucket,
 * IRI, definition, relations and a link to its page. Rendered under the frame
 * (index.js), so the diagram keeps its whole width. */
function FocusPanel({graph, nodeId, onClose}) {
  const node = graph.nodes.find((n) => n.id === nodeId);
  if (!node) return null;
  const group = graph.groups.find((g) => g.id === node.group);
  const byId = new Map(graph.nodes.map((n) => [n.id, n]));
  const outgoing = graph.edges.filter((e) => e.source === nodeId);
  const incoming = graph.edges.filter((e) => e.target === nodeId);
  const relation = (e, other) => (
    <li key={e.id}>
      {e.source === nodeId ? (
        <>
          <em>{e.label}</em> → {byId.get(other).label}
        </>
      ) : (
        <>
          {byId.get(other).label} → <em>{e.label}</em>
        </>
      )}
    </li>
  );
  return (
    <div
      className={clsx(styles.panel, styles[`tone-${node.tone ?? node.ontology ?? 'neutral'}`])}
      role="region"
      aria-label={node.label}>
      <button type="button" className={styles.panelClose} onClick={onClose} aria-label="Close">
        ×
      </button>
      <div className={styles.panelMain}>
        {group && <span className={styles.panelChip}>{group.label}</span>}
        <strong className={styles.panelTitle}>{node.label}</strong>
        {node.details?.map((d) => (
          <span key={d} className={styles.panelId}>
            {d}
          </span>
        ))}
        {node.description && <p className={styles.panelText}>{node.description}</p>}
        {node.url && (
          <Link className={styles.panelLink} to={node.url}>
            Open the {node.label} page →
          </Link>
        )}
      </div>
      <div className={styles.panelRelations}>
        {outgoing.length > 0 && (
          <>
            <span className={styles.panelHeading}>Outgoing ({outgoing.length})</span>
            <ul className={styles.panelList}>{outgoing.map((e) => relation(e, e.target))}</ul>
          </>
        )}
        {incoming.length > 0 && (
          <>
            <span className={styles.panelHeading}>Incoming ({incoming.length})</span>
            <ul className={styles.panelList}>{incoming.map((e) => relation(e, e.source))}</ul>
          </>
        )}
      </div>
    </div>
  );
}

/**
 * @param graph   normalized graph (model.js)
 * @param onReady called once React Flow is initialized
 * @param onHeight called with the frame height that shows the whole graph at
 *                 the zoom imposed by the width (never above 1)
 * @param panelSlot element under the frame for the focus panel (layout="fixed")
 */
export default function FlowCanvas({graph, title, onReady, onHeight, panelSlot}) {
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

  // layout="fixed": hover shows a node's neighbourhood, a click focuses it
  // (zoom, side panel); everything else is dimmed.
  const {selected, setSelected, setHovered, focus} = useFocus(graph);
  const shownNodes = useMemo(() => {
    if (!focus) return nodes;
    const groupsLit = new Set(graph.nodes.filter((n) => focus.ids.has(n.id)).map((n) => `group:${n.group}`));
    return nodes.map((n) => {
      if (n.type === 'cluster') return n.id === '__bounds' ? n : {...n, data: {...n.data, dimmed: !groupsLit.has(n.id)}};
      return {...n, data: {...n.data, dimmed: !focus.ids.has(n.id), selected: n.id === selected}};
    });
  }, [nodes, focus, selected, graph]);
  const shownEdges = useMemo(() => {
    if (!focus) return edges;
    return edges.map((e) => {
      const lit = focus.edgeIds.has(e.id);
      const state = lit ? 'lit' : 'dimmed';
      return {...e, className: clsx(e.className, state), animated: lit && Boolean(selected), data: {...e.data, state}};
    });
  }, [edges, focus, selected]);
  const interactive = graph.fixed
    ? {
        // A click on a zone counts as a click on the background.
        onNodeClick: (_, n) => setSelected((cur) => (n.type === 'cluster' || cur === n.id ? null : n.id)),
        onNodeMouseEnter: (_, n) => n.type !== 'cluster' && setHovered(n.id),
        onNodeMouseLeave: () => setHovered(null),
        onPaneClick: () => setSelected(null),
      }
    : {};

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
  // A fixed layout is drawn to be read whole: no zoom controls or minimap.
  const large = !graph.fixed && (graph.nodes.length >= LARGE || fitZoom < 0.7);

  return (
    <div ref={ref} className={styles.canvas} aria-hidden="true">
      {width > 0 && (
        <ReactFlow
          nodes={shownNodes}
          edges={shownEdges}
          {...interactive}
          nodeTypes={nodeTypes}
          edgeTypes={edgeTypes}
          colorMode={colorMode}
          proOptions={PRO_OPTIONS}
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
          {graph.fixed && <FocusView graph={graph} selected={selected} />}
          <Background gap={24} size={1} className={styles.background} />
          {large && <Controls showInteractive={false} position="bottom-left" className={styles.controls} />}
          {large && !coarse && <ZoomedMiniMap fitZoom={fitZoom} />}
        </ReactFlow>
      )}
      {selected &&
        panelSlot &&
        createPortal(<FocusPanel graph={graph} nodeId={selected} onClose={() => setSelected(null)} />, panelSlot)}
    </div>
  );
}
