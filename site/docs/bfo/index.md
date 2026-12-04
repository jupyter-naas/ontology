---
title: BFO Overview
sidebar_label: BFO Overview
sidebar_position: 1
---

import OntologyGraph from '@site/src/components/OntologyGraph';

# Basic Formal Ontology (BFO)

**Basic Formal Ontology (BFO)** is the top-level ontology under everything on this site. It is a small set of very general classes (continuant, occurrent, quality, role, process...) and the relations between them, standardized as ISO/IEC 21838-2. ABI ships BFO 2020 (`bfo-core.ttl`) in its `naas-abi-core` package, and every CCO, ABI and application class is a subclass of one of these terms.

The pages in this section are generated from that file. A BFO page is indexed by search engines when ABI uses the term outside BFO and CCO, so the page can say where; the others stay available for navigation.

## The seven buckets

ABI reads BFO through seven questions, the "seven buckets". Each class in an ABI model answers one of them:

| Bucket | Question | BFO class |
|---|---|---|
| WHO / WHAT | What material things take part? | [material entity](/bfo/material-entity) |
| WHERE | Where does it happen? | [site](/bfo/site), [spatial region](/bfo/spatial-region) |
| WHEN | When does it happen? | [temporal region](/bfo/temporal-region), [temporal instant](/bfo/temporal-instant) |
| HOW IT IS | What is it like? | [quality](/bfo/quality) |
| WHY | What can it do, what position does it hold? | [role](/bfo/role), [disposition](/bfo/disposition), [function](/bfo/function) |
| HOW IT HAPPENS | What happens? | [process](/bfo/process) |
| HOW WE KNOW | What information records it? | [generically dependent continuant](/bfo/generically-dependent-continuant) |

<OntologyGraph
  title="BFO entity hierarchy and the seven buckets"
  groups={[
    {id: 'c', label: 'Continuants (persist through time)'},
    {id: 'o', label: 'Occurrents (happen in time)'},
  ]}
  nodes={[
    {id: 'Entity', ontology: 'bfo', url: '/bfo/entity', label: 'Entity', details: ['BFO_0000001']},
    {id: 'Continuant', group: 'c', ontology: 'bfo', url: '/bfo/continuant', label: 'Continuant', details: ['BFO_0000002']},
    {id: 'IC', group: 'c', ontology: 'bfo', url: '/bfo/independent-continuant', label: 'Independent Continuant', details: ['BFO_0000004', 'WHAT/WHO - Materials']},
    {id: 'DC', group: 'c', ontology: 'bfo', label: 'Dependent Continuant'},
    {id: 'GDC', group: 'c', ontology: 'bfo', url: '/bfo/generically-dependent-continuant', label: 'Generically Dependent Continuant', details: ['BFO_0000031', 'HOW-WE-KNOW - Information']},
    {id: 'SDC', group: 'c', ontology: 'bfo', url: '/bfo/specifically-dependent-continuant', label: 'Specifically Dependent Continuant', details: ['BFO_0000020']},
    {id: 'Quality', group: 'c', ontology: 'bfo', url: '/bfo/quality', label: 'Quality', details: ['BFO_0000019', 'HOW-IT-IS - Qualities']},
    {id: 'Realizable', group: 'c', ontology: 'bfo', url: '/bfo/realizable-entity', label: 'Realizable Entity', details: ['BFO_0000017', 'WHY-POTENTIAL - Realizable']},
    {id: 'Occurrent', group: 'o', ontology: 'bfo', url: '/bfo/occurrent', label: 'Occurrent', details: ['BFO_0000003']},
    {id: 'Process', group: 'o', ontology: 'bfo', url: '/bfo/process', label: 'Process', details: ['BFO_0000015', 'HOW-IT-HAPPENS - Process']},
    {id: 'TR', group: 'o', ontology: 'bfo', url: '/bfo/temporal-region', label: 'Temporal Region', details: ['BFO_0000008', 'WHEN - Time']},
    {id: 'SR', group: 'o', ontology: 'bfo', url: '/bfo/spatial-region', label: 'Spatial Region', details: ['BFO_0000006', 'WHERE - Space']},
  ]}
  edges={[
    'Entity -> Continuant', 'Entity -> Occurrent',
    'Continuant -> IC', 'Continuant -> DC', 'DC -> GDC', 'DC -> SDC', 'SDC -> Quality', 'SDC -> Realizable',
    'Occurrent -> Process', 'Occurrent -> TR', 'Occurrent -> SR',
  ]}
/>

## Key classes

- **[Entity](/bfo/entity)**: the root. Everything is either a [continuant](/bfo/continuant) or an [occurrent](/bfo/occurrent).
- **Continuants** exist in full at any time they exist:
  - [independent continuant](/bfo/independent-continuant), [material entity](/bfo/material-entity), [object](/bfo/object), [object aggregate](/bfo/object-aggregate), [site](/bfo/site);
  - [specifically dependent continuant](/bfo/specifically-dependent-continuant): [quality](/bfo/quality), [realizable entity](/bfo/realizable-entity), [role](/bfo/role), [disposition](/bfo/disposition), [function](/bfo/function);
  - [generically dependent continuant](/bfo/generically-dependent-continuant): information that can be copied from one bearer to another.
- **Occurrents** unfold in time: [process](/bfo/process), [process boundary](/bfo/process-boundary), [history](/bfo/history), [temporal region](/bfo/temporal-region), [temporal instant](/bfo/temporal-instant).

## Key relations

- [has participant](/bfo/has-participant) / [participates in](/bfo/participates-in): a process and the continuants involved in it.
- [occurs in](/bfo/occurs-in) and [occupies temporal region](/bfo/occupies-temporal-region): where and when a process happens.
- [bearer of](/bfo/bearer-of) / [inheres in](/bfo/inheres-in): a quality or realizable entity and the thing that has it.
- [realizes](/bfo/realizes): a process brings about a role, disposition or function.
- [generically depends on](/bfo/generically-depends-on) and [is concretized by](/bfo/is-concretized-by): information and its carriers.
- [continuant part of](/bfo/continuant-part-of) and [located in](/bfo/located-in): parts and locations.

## FAQ

### What is the difference between a continuant and an occurrent?

A continuant (a person, a document, a role) exists as a whole at every moment it exists and can change over time. An occurrent (a meeting, a job, a period) unfolds in time and has temporal parts: the first hour of a meeting is a part of the meeting.

### Why do ABI models use BFO IRIs such as `BFO_0000015`?

BFO identifies its terms with OBO identifiers (`http://purl.obolibrary.org/obo/BFO_0000015` is process). The label can be translated or reworded; the identifier stays. ABI's own mirror classes (for example [abi:process](/abi/process)) are declared equivalent to these BFO classes.

### Why are some BFO pages not indexed by search engines?

A BFO term that no ABI file uses outside BFO and CCO has nothing to add to the official BFO documentation, so its page carries `noindex, follow`. It is still part of the site, the sidebar and the hierarchy diagrams.

## See also

- [Top-level ontology](/ontology-essentials/top-level): how ABI applies BFO and the seven buckets.
- [Common Core Ontologies](/cco): mid-level classes defined on top of BFO.
- [Process-centric routing](/ontology-essentials/process-routing): routing AI work by BFO process type.

## Learn more on docs.naas.ai

import RelatedDocs from '@site/src/components/RelatedDocs';

<RelatedDocs />
