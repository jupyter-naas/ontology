// Automatic layout with dagre. Loaded with React Flow, in the lazy chunk.
import dagre from '@dagrejs/dagre';
import {NODE_WIDTH, fixedBounds, nodeHeight} from './model';

const GAP = 20;
const GROUP_PAD = 14;
const GROUP_LABEL = 22;
const CHILDREN_BOX = '__children';

function size(node) {
  return {width: NODE_WIDTH, height: nodeHeight(node)};
}

/** Columns for a box of subclasses, from the container width. Small screens
 * still get two columns: fitView zooms out a little rather than stacking. */
export function columnsFor(width, count) {
  const fit = Math.floor((width * 1.15) / (NODE_WIDTH + GAP));
  return Math.max(2, Math.min(count, fit, 6));
}

function dagreGraph(direction) {
  const g = new dagre.graphlib.Graph({compound: true, multigraph: true});
  g.setGraph({rankdir: direction, nodesep: GAP + 8, ranksep: 56, edgesep: 12, marginx: 8, marginy: 8});
  g.setDefaultEdgeLabel(() => ({}));
  return g;
}

function flowNode(node, box, extra = {}) {
  return {
    id: node.id,
    type: 'ontology',
    position: {x: box.x - box.width / 2, y: box.y - box.height / 2},
    width: box.width,
    height: box.height,
    data: node,
    draggable: false,
    ...extra,
  };
}

/**
 * layout="fixed": groups and nodes where the author put them (absolute x, y),
 * edges from one side of a node to a side of another (`from` / `to`: top,
 * bottom, left, right, optionally `@0.2` for the position along the side),
 * drawn as rounded steps. For diagrams whose arrangement carries meaning,
 * such as the seven buckets.
 */
function fixedLayout(graph) {
  // Invisible frame over the whole drawing: fitView and the frame height only
  // count nodes, and edges may loop outside them (under the bottom row).
  const bounds = fixedBounds(graph);
  const nodes = [
    {
      id: '__bounds',
      type: 'cluster',
      position: {x: 0, y: 0},
      width: bounds.width,
      height: bounds.height,
      data: {label: ''},
      style: {visibility: 'hidden'},
      selectable: false,
      draggable: false,
      zIndex: -2,
    },
  ];
  for (const grp of graph.groups) {
    nodes.push({
      id: `group:${grp.id}`,
      type: 'cluster',
      position: {x: grp.x, y: grp.y},
      width: grp.width,
      height: grp.height,
      data: {label: grp.label, tone: grp.tone},
      selectable: false,
      draggable: false,
      zIndex: -1,
    });
  }
  // Each edge end is a port: a side, and a position along it (`bottom@0.8`,
  // default the middle). Distinct ports keep edges from sharing segments.
  const ports = new Map(graph.nodes.map((n) => [n.id, new Map()]));
  const port = (nodeId, kind, spec) => {
    const [side, at = '0.5'] = spec.split('@');
    const id = `${kind}-${side}@${at}`;
    ports.get(nodeId).set(id, {id, kind, side, at: Number(at)});
    return id;
  };
  const edges = graph.edges.map((e) => ({
    id: e.id,
    source: e.source,
    target: e.target,
    sourceHandle: port(e.source, 's', e.from ?? 'bottom'),
    targetHandle: port(e.target, 't', e.to ?? 'top'),
    type: 'step',
    className: e.dashed ? 'dashed' : undefined,
    data: {label: e.label, offset: e.offset, loopY: e.loopY, turnY: e.turnY, labelAt: e.labelAt},
  }));
  for (const n of graph.nodes) {
    const width = n.width ?? NODE_WIDTH;
    nodes.push({
      ...flowNode(n, {x: n.x + width / 2, y: n.y + nodeHeight(n) / 2, width, height: nodeHeight(n)}),
      data: {...n, ports: [...ports.get(n.id).values()]},
    });
  }
  return {nodes, edges, direction: 'TB'};
}

/**
 * Returns React Flow `nodes` and `edges`. Class hierarchies (graphs with a
 * `focus`) whose subclasses don't fit on one row get them in a grid box
 * hanging from the class, instead of one very wide row.
 */
export function layoutGraph(graph, width) {
  if (graph.fixed) return fixedLayout(graph);
  const direction = graph.direction === 'LR' ? 'LR' : 'TB';
  const kids = graph.focus ? graph.nodes.filter((n) => n.role === 'child' || n.role === 'more') : [];
  const cols = columnsFor(width, kids.length);
  const boxed = kids.length > cols;
  const boxedIds = new Set(boxed ? kids.map((n) => n.id) : []);

  const g = dagreGraph(direction);
  const groups = new Map(graph.groups.map((grp) => [grp.id, grp]));
  for (const grp of graph.groups) {
    g.setNode(`group:${grp.id}`, {label: grp.label});
  }
  for (const n of graph.nodes) {
    if (boxedIds.has(n.id)) continue;
    g.setNode(n.id, size(n));
    if (n.group && groups.has(n.group)) g.setParent(n.id, `group:${n.group}`);
  }
  let grid = null;
  if (boxed) {
    const rows = Math.ceil(kids.length / cols);
    const heights = kids.map(nodeHeight);
    const rowHeight = Math.max(...heights);
    grid = {
      rows,
      rowHeight,
      width: cols * NODE_WIDTH + (cols - 1) * GAP + 2 * GROUP_PAD,
      height: rows * rowHeight + (rows - 1) * GAP + 2 * GROUP_PAD + GROUP_LABEL,
    };
    g.setNode(CHILDREN_BOX, {width: grid.width, height: grid.height});
    g.setEdge(graph.focus, CHILDREN_BOX, {}, 'box');
  }
  for (const e of graph.edges) {
    if (boxedIds.has(e.target)) continue;
    g.setEdge(
      e.source,
      e.target,
      e.label ? {label: e.label, width: e.label.length * 6.5 + 8, height: 18, labelpos: 'c'} : {},
      e.id,
    );
  }
  dagre.layout(g);

  const nodes = [];
  const edges = [];
  // Groups first: React Flow wants parents before their children.
  const origin = new Map();
  for (const grp of graph.groups) {
    const box = g.node(`group:${grp.id}`);
    if (!box || !box.width) continue;
    const x = box.x - box.width / 2 - GROUP_PAD;
    const y = box.y - box.height / 2 - GROUP_PAD - GROUP_LABEL;
    origin.set(grp.id, {x, y});
    nodes.push({
      id: `group:${grp.id}`,
      type: 'cluster',
      position: {x, y},
      width: box.width + 2 * GROUP_PAD,
      height: box.height + 2 * GROUP_PAD + GROUP_LABEL,
      data: {label: grp.label},
      selectable: false,
      draggable: false,
      zIndex: -1,
    });
  }
  for (const n of graph.nodes) {
    if (boxedIds.has(n.id)) continue;
    const box = {...g.node(n.id)};
    const parent = n.group && origin.get(n.group);
    const node = flowNode(n, box);
    if (parent) {
      node.parentId = `group:${n.group}`;
      node.position = {x: node.position.x - parent.x, y: node.position.y - parent.y};
    }
    nodes.push(node);
  }
  if (boxed) {
    const box = g.node(CHILDREN_BOX);
    const x0 = box.x - box.width / 2;
    const y0 = box.y - box.height / 2;
    nodes.push({
      id: CHILDREN_BOX,
      type: 'cluster',
      position: {x: x0, y: y0},
      width: box.width,
      height: box.height,
      data: {label: `Subclasses (${graph.nodes.filter((n) => n.role === 'child').length}${kids.some((k) => k.role === 'more') ? '+' : ''})`},
      selectable: false,
      draggable: false,
      zIndex: -1,
    });
    // Center the last, incomplete row.
    kids.forEach((n, i) => {
      const row = Math.floor(i / cols);
      const inRow = row === grid.rows - 1 ? kids.length - row * cols : cols;
      const offset = ((cols - inRow) * (NODE_WIDTH + GAP)) / 2;
      const col = i % cols;
      const h = nodeHeight(n);
      nodes.push({
        ...flowNode(n, {x: 0, y: 0, width: NODE_WIDTH, height: h}),
        parentId: CHILDREN_BOX,
        position: {
          x: GROUP_PAD + offset + col * (NODE_WIDTH + GAP),
          y: GROUP_PAD + GROUP_LABEL + row * (grid.rowHeight + GAP) + (grid.rowHeight - h) / 2,
        },
      });
    });
    edges.push({
      id: 'box',
      source: graph.focus,
      target: CHILDREN_BOX,
      type: 'routed',
      data: {points: g.edge({v: graph.focus, w: CHILDREN_BOX, name: 'box'}).points},
    });
  }
  // Edges follow the routes computed by dagre (around nodes and labels).
  for (const e of graph.edges) {
    if (boxedIds.has(e.target)) continue;
    const route = g.edge({v: e.source, w: e.target, name: e.id});
    edges.push({
      id: e.id,
      source: e.source,
      target: e.target,
      type: 'routed',
      className: e.dashed ? 'dashed' : undefined,
      data: {points: route.points, label: e.label, labelX: route.x, labelY: route.y},
    });
  }
  return {nodes, edges, direction};
}
