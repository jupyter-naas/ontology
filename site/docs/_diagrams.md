---
title: Diagrams
description: How to draw diagrams in the ontology documentation with the OntologyGraph component.
---

{/* Contributor guide. Files starting with "_" are not published. */}

# Diagrams

Every diagram on ontology.naas.ai is an `<OntologyGraph>` (React Flow). Don't
add Mermaid blocks or diagram images (PNG, SVG): they can't link to class
pages, don't follow the theme, and their text is lost for search engines.

The component, its props and its data format are documented in
[`src/components/OntologyGraph/README.md`](../src/components/OntologyGraph/README.md).
Class pages get their hierarchy diagram from the generator; this guide is for
hand-written pages.

## Minimal example

```mdx
import OntologyGraph from '@site/src/components/OntologyGraph';

<OntologyGraph
  title="Agent-Role pattern: an agent bears a role, realized by the acts it performs"
  nodes={[
    {id: 'Agent', ontology: 'cco', url: '/cco/agent', label: 'Agent', details: ['cco:Agent']},
    {id: 'Role', ontology: 'bfo', url: '/bfo/role', label: 'Role', details: ['bfo:Role']},
    {id: 'Act', ontology: 'cco', url: '/cco/act', label: 'Act', details: ['cco:Act']},
  ]}
  edges={['Agent -> Role: bears', 'Role -> Act: realized by', 'Agent -> Act: performs']}
/>
```

Put the `import` once, right after the front matter.

## Colors

Colors are never written in a diagram: each node takes the tone of its
ontology, from the docs.naas.ai design tokens, in both themes.

| `ontology` | Badge | Use for |
|---|---|---|
| `bfo` | BFO | BFO classes and the top level |
| `cco` | CCO | CCO classes and the mid level |
| `abi` | ABI | ABI classes and the domain level |
| `applications` | App | Application ontologies |
| none | none | Anything else: requests, engines, steps, metrics |

- A node that isn't a term but belongs to a level (a `.ttl` file, a module)
  takes its ontology with `badge: false`.
- Don't use color to mean anything else (status, importance): use a group or
  an edge label.

## Labels

- `label` is the term label as written on its class page ("Information Content
  Entity"), or a short noun phrase. No `<br/>`, no Markdown.
- Put IRIs, CURIEs (`cco:Agent`), file names and bullet points in `details`,
  one line per item.
- Link every node that has a class page (`url: '/{ontology}/{slug}'`), and
  nothing else. Check the links in the preview.
- Edge labels are relations, lower case, as in the ontology (`bears`,
  `realized by`, `has_member`).
- Give every diagram a `title`: one sentence saying what it shows. It is the
  accessible name and heads the text version.

## Layout

- Hierarchies go top to bottom (default `direction="TB"`), edges from parent
  to child. Use `direction="LR"` for pipelines and module maps.
- Use `groups` for what Mermaid `subgraph`s did (levels, layers, stages). Every
  node of a group sets `group: '<id>'`.
- Keep diagrams small: about 15 nodes and 7 siblings per parent. A wider
  diagram is scaled down to fit the column and becomes hard to read on mobile;
  split it instead.
- Diagrams are centered and sized automatically. Don't set `height` unless the
  computed one is wrong.

## Checklist

- [ ] No Mermaid block, no diagram image.
- [ ] Every term node has `ontology` and, when it has a page, `url`.
- [ ] `title` set; labels and details are plain text.
- [ ] Checked in the preview: dark, light and a 375 px wide screen.
