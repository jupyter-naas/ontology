# OntologyGraph

Ontology diagrams for ontology.naas.ai, drawn with
[React Flow](https://reactflow.dev) (`@xyflow/react`) and laid out with
[dagre](https://github.com/dagrejs/dagre). It replaces Mermaid (issue #9).
Writing conventions for authors are in
[`site/docs/_diagrams.md`](../../../docs/_diagrams.md).

## What a reader gets

- **At build time** the component renders a static HTML equivalent: a nested
  list of the nodes, following the edges, with links (`StaticGraph.js`). It is
  in the page HTML, so crawlers, readers without JavaScript and screen readers
  get every label and link.
- **In the browser**, when the diagram comes within 300 px of the viewport, the
  React Flow chunk (`FlowCanvas.js` + `@xyflow/react` + dagre + CSS) is loaded
  with `React.lazy`. Pages without diagrams never request it, and neither do
  readers who don't scroll to one.
- Once the canvas is ready, the list is kept for screen readers (visually
  hidden) and comes back on screen when a keyboard user tabs into its links.
  The canvas itself is `aria-hidden`.
- The graph is **centered**: React Flow `fitView` on load, and again whenever
  the container is resized or the layout changes (`AutoFit`). The figure takes
  the full width of the content column, so it is centered in it on desktop and
  mobile. The frame height then adapts to the graph (between 160 and 900 px, at
  most 85% of the window).
- Nodes link to their class page; the definition shows on hover. Zoom is
  bounded (0.1 to 2), panning stays around the graph, scroll wheel and touch
  scrolling keep scrolling the page. Zoom controls appear on large diagrams
  (20 nodes or more, or a fitted zoom below 0.7); the minimap appears once the
  reader zooms into one, on desktop.
- Colors come from the docs.naas.ai tokens (`src/css/tokens.css`), so the
  diagram follows the dark and light themes. One tone and badge per ontology:

  | `ontology` | Badge | Token |
  |---|---|---|
  | `bfo` | BFO | `--iface-beta` (amber) |
  | `cco` | CCO | `--callout-info` (blue) |
  | `abi` | ABI | `--primary` (green) |
  | `applications` | App | `--destructive` (rose) |
  | none | none | `--muted-foreground` (gray) |

## Usage in MDX

```mdx
import OntologyGraph from '@site/src/components/OntologyGraph';

<OntologyGraph
  title="Agent-Role pattern"
  groups={[{id: 'cco', label: 'CCO'}]}
  nodes={[
    {id: 'Agent', ontology: 'cco', url: '/cco/agent', label: 'Agent', details: ['cco:Agent'], group: 'cco'},
    {id: 'Role', ontology: 'bfo', url: '/bfo/role', label: 'Role'},
  ]}
  edges={['Agent -> Role: bears']}
/>
```

Or with a data object, e.g. the JSON written by the generator:

```mdx
import hierarchy from '@site/src/data/ontology/_graph/cco/information-content-entity.json';

<OntologyGraph data={hierarchy} title="…" />
```

### Props

| Prop | Type | |
|---|---|---|
| `data` | `{nodes, edges, groups?, direction?, focus?}` | Whole graph in one object. Individual props below win over it. |
| `nodes` | `Node[]` | See below. |
| `edges` | `(Edge \| [source, target] \| string)[]` | `{source, target, label?, dashed?}`, a pair, or the shorthand `"a -> b"` / `"a -> b: label"`. |
| `groups` | `{id, label}[]` | Visual groups (Mermaid `subgraph`). |
| `direction` | `"TB"` (default) \| `"LR"` | Top-to-bottom for hierarchies. |
| `title` | string | Accessible name of the figure, shown above the static list. |
| `height` | number | Fixed frame height in px (default: computed). |

| `layout` | `"fixed"` | Positions given by the author instead of dagre (see below). |

`Node`: `{id, label, ontology?, url?, description?, details?, group?, role?, badge?, tone?}`

### `layout="fixed"`

For diagrams whose arrangement carries meaning (the seven buckets on the
home page and `/abi`). No dagre, no zoom controls or minimap:

- groups: `{id, label, tone?, x, y, width, height}`, drawn as zones, tinted
  with `tone`;
- nodes: `x`, `y` (top-left corner, absolute) and an optional `width`
  (default 200; the height follows the text);
- edges: `{source, target, label?, from?, to?, offset?, loopY?, turnY?, labelAt?}`. `from` /
  `to` are the sides the edge leaves and enters (`top`, `bottom`, `left`,
  `right`; default bottom to top), optionally with a position along the side
  (`bottom@0.8`: at 80% of the width; default the middle). Give edges distinct
  ports so they don't share segments. `offset` is how far the edge goes before
  turning, `loopY` the absolute height of a loop between two `bottom` ends
  (it stays put when a card grows), `turnY` the height of the horizontal run
  of a bottom-to-top edge (to stack the edges leaving one side), `labelAt`
  `[x, y]` the label's center.

Nodes are focusable: hovering one lights it, its neighbours and their edges
and fades the rest; a click zooms onto that neighbourhood and opens a panel
under the diagram with the node's zone, `details`, `description`, its
relations and a link to `url` (× or a click on the background closes it).
Nodes link through the panel, not directly.

Tones of the seven buckets, for groups and nodes (colors of the Nexus ontology
view): `who`, `what`, `when`, `where`, `howitis`, `why`, `howweknow`.

- `ontology`: `bfo`, `cco`, `abi` or `applications`: tone and badge.
  `badge: false` keeps the tone without the badge (for nodes that are not
  terms, e.g. a file). `tone` sets the tone alone.
- `url`: internal link (`/{ontology}/{slug}`, ADR 0001 D3). Broken links
  don't fail the build (`onBrokenLinks: "ignore"`), so check them in the
  preview.
- `description`: tooltip (term definition).
- `details`: extra lines under the label (IDs, file names, bullet points).
- `role`: `focus` (the class of the page, highlighted), `ancestor`, `child`,
  `more` (set by the generator).

## Class pages

`generator/graph.py` writes one graph per class to
`site/src/data/ontology/_graph/{ontology}/{slug}.json` (build output,
git-ignored): all named ancestors, the class (`focus`) and up to 10 direct
subclasses, plus a `+N more subclasses` node linking to the page's
"Subclasses" section. Its hook in `generator/generate.py` adds to every class
page:

```mdx
import OntologyGraph from '@site/src/components/OntologyGraph';
import hierarchy from '@site/src/data/ontology/_graph/cco/information-content-entity.json';

## Hierarchy

<OntologyGraph data={hierarchy} title={"Position of … in the class hierarchy: …"} />
```

When a class has more subclasses than fit on one row, they are drawn in a grid
box below the class instead of a very wide row.

### Wiring into the `<OntologyClass>` template (#8)

#8 exposes a "hierarchy" slot. Once both land, the slot renders the same
component with the same data, and `with_graph_block` in `generator/graph.py`
stops adding its own "Hierarchy" section:

```jsx
// in the generated page, passed to the template
<OntologyClass data={term} hierarchy={<OntologyGraph data={hierarchy} title={…} />} />
// or, inside the template, if the page passes the graph JSON
{hierarchy && <OntologyGraph data={hierarchy} title={`Position of ${term.label} in the class hierarchy`} />}
```

The graph JSON stays a separate, lean import (short node ids, `[parent, child]`
edges, definitions trimmed to 120 characters; about 1.7 KB per class, ~4 MB in
total). Never import the full term JSON (`site/src/data/ontology/{ontology}/{slug}.json`)
for the diagram: 3,500 pages importing it exhausts the webpack heap.

## Files

| File | Role | Loaded |
|---|---|---|
| `index.js` | Figure, static list, lazy loading | with the page |
| `model.js` | Props normalization, height estimate, tree for the list | with the page |
| `StaticGraph.js` | Static HTML equivalent | with the page |
| `FlowCanvas.js` | React Flow canvas, custom nodes and edges, fit and resize | lazy chunk |
| `layout.js` | dagre layout, groups, subclass grid | lazy chunk |
| `styles.module.css` | Theme (tokens) | with the page |
