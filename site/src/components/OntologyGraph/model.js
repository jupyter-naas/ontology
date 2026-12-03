// Graph model shared by the static (server-rendered) list and the React Flow
// canvas. Light on purpose: it ships with every page that has a diagram,
// while React Flow and the layout engine only load when the diagram is shown.

export const ONTOLOGIES = {
  bfo: {badge: 'BFO', name: 'Basic Formal Ontology'},
  cco: {badge: 'CCO', name: 'Common Core Ontologies'},
  abi: {badge: 'ABI', name: 'ABI ontology'},
  applications: {badge: 'App', name: 'Application ontologies'},
};

export const NODE_WIDTH = 200;
const LINE_HEIGHT = 17;
const CHARS_PER_LINE = 26;

const EDGE_RE = /^\s*(.+?)\s*-{1,2}>\s*(.+?)\s*(?::\s*(.+))?$/;

/** Accepts edges as objects `{source, target, label?, dashed?}`, pairs
 * `[source, target]` (generator output) or strings `"A -> B"` / `"A -> B: label"`. */
function parseEdge(edge, index) {
  if (Array.isArray(edge)) {
    return {id: `e${index}`, source: String(edge[0]), target: String(edge[1]), label: edge[2]};
  }
  if (typeof edge === 'string') {
    const m = edge.match(EDGE_RE);
    if (!m) {
      throw new Error(`OntologyGraph: cannot parse edge "${edge}"`);
    }
    return {id: `e${index}`, source: m[1], target: m[2], label: m[3]};
  }
  return {id: edge.id ?? `e${index}`, ...edge};
}

function wrapCount(text) {
  return Math.max(1, Math.ceil(String(text).length / CHARS_PER_LINE));
}

/** Estimated node height, used for the layout (nodes get this exact height). */
export function nodeHeight(node) {
  const badge = node.ontology || node.role === 'focus' ? 18 : 0;
  const label = Math.min(wrapCount(node.label), 3) * LINE_HEIGHT;
  const details = (node.details ?? []).reduce((sum, line) => sum + wrapCount(line) * 15, 0);
  return 22 + badge + label + (details ? details + 6 : 0);
}

/**
 * Normalizes the props of <OntologyGraph>: either `data` (generator JSON or a
 * hand-written object) or `nodes` / `edges` / `groups` / `direction`.
 */
export function normalize({data, nodes, edges, groups, direction, layout}) {
  const src = data ?? {};
  const allNodes = (nodes ?? src.nodes ?? []).map((n) => ({...n, id: String(n.id)}));
  const ids = new Set(allNodes.map((n) => n.id));
  const allEdges = (edges ?? src.edges ?? []).map(parseEdge);
  for (const e of allEdges) {
    for (const end of [e.source, e.target]) {
      if (!ids.has(end)) {
        throw new Error(`OntologyGraph: edge ${e.source} -> ${e.target} uses unknown node "${end}"`);
      }
    }
  }
  return {
    direction: direction ?? layout ?? src.direction ?? 'TB',
    focus: src.focus ?? allNodes.find((n) => n.role === 'focus')?.id ?? null,
    nodes: allNodes,
    edges: allEdges,
    groups: groups ?? src.groups ?? [],
  };
}

/** Number of layers of the longest path (cycles are ignored). */
function depth(graph) {
  const out = new Map(graph.nodes.map((n) => [n.id, []]));
  graph.edges.forEach((e) => out.get(e.source).push(e.target));
  const memo = new Map();
  const visit = (id, stack) => {
    if (memo.has(id)) return memo.get(id);
    if (stack.has(id)) return 0;
    stack.add(id);
    let d = 1;
    for (const t of out.get(id)) d = Math.max(d, 1 + visit(t, stack));
    stack.delete(id);
    memo.set(id, d);
    return d;
  };
  return Math.max(1, ...graph.nodes.map((n) => visit(n.id, new Set())));
}

/** Canvas height (px) before layout, so the page doesn't jump when the
 * diagram replaces the static list. */
export function estimateHeight(graph) {
  const tallest = Math.max(48, ...graph.nodes.map(nodeHeight));
  if (graph.direction === 'LR') {
    const perLayer = new Map();
    graph.nodes.forEach((n) => perLayer.set(n.group ?? '', (perLayer.get(n.group ?? '') ?? 0) + 1));
    const rows = Math.max(...perLayer.values(), 1);
    return clamp(rows * (tallest + 24) + 80, 240, 520);
  }
  const kids = graph.focus ? graph.nodes.filter((n) => n.role === 'child' || n.role === 'more') : [];
  if (kids.length > 4) {
    // Class hierarchy whose subclasses go in a grid box (see layout.js).
    const kidIds = new Set(kids.map((n) => n.id));
    const core = {
      nodes: graph.nodes.filter((n) => !kidIds.has(n.id)),
      edges: graph.edges.filter((e) => !kidIds.has(e.target)),
    };
    const rows = Math.ceil(kids.length / 4);
    const rowHeight = Math.max(...kids.map(nodeHeight));
    return clamp(depth(core) * (tallest + 56) + rows * (rowHeight + 20) + 110, 220, 760);
  }
  const layers = depth(graph) + (graph.groups.length ? 1 : 0);
  return clamp(layers * (tallest + 56) + 40, 220, 680);
}

function clamp(v, lo, hi) {
  return Math.min(hi, Math.max(lo, v));
}

/**
 * Nested tree for the static list: roots are the nodes without incoming edges
 * (or the first node of a cycle); a node reached from several parents is
 * listed under each of them, and expanded once per branch.
 */
export function toTree(graph) {
  const byId = new Map(graph.nodes.map((n) => [n.id, n]));
  const out = new Map(graph.nodes.map((n) => [n.id, []]));
  const indegree = new Map(graph.nodes.map((n) => [n.id, 0]));
  for (const e of graph.edges) {
    out.get(e.source).push(e);
    indegree.set(e.target, indegree.get(e.target) + 1);
  }
  const seen = new Set();
  const build = (id, viaEdge, path) => {
    seen.add(id);
    const children = path.has(id)
      ? []
      : out.get(id).map((e) => build(e.target, e, new Set([...path, id])));
    return {node: byId.get(id), edge: viaEdge, children};
  };
  const roots = graph.nodes.filter((n) => indegree.get(n.id) === 0).map((n) => build(n.id, null, new Set()));
  for (const n of graph.nodes) {
    if (!seen.has(n.id)) roots.push(build(n.id, null, new Set()));
  }
  return roots;
}
