---
title: BFO Overview
sidebar_label: BFO Overview
sidebar_position: 1
---

import OntologyGraph from '@site/src/components/OntologyGraph';

# Basic Formal Ontology (BFO) - Slim

The **BFO Slim** provides the essential foundational framework for the Naas Ontology. This is a focused subset of [BFO 2020](https://github.com/bfo-ontology) containing only the core classes needed for AI agent and system modeling.

## BFO 7 Buckets Framework

BFO organizes reality using the mnemonic: *"What and who are the materials, how-they-are their qualities, why they can do something are realizable, how-it-happens is the process, when and where give time and space, and how-we-know is the information."*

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

## Navigation Guide

- **[Continuant](/bfo/continuant)** - Entities that persist through time
- **[Occurrent](/bfo/occurrent)** - Entities that happen in time (includes spatial & temporal regions)
- **[Relations](/bfo/relations)** - Fundamental connections between entities

## See Also

- [Ontology Essentials - Top-Level](/ontology-essentials/top-level) - Detailed BFO implementation in Naas
- [CCO Extensions](/cco) - Mid-level concepts building on BFO
- [Process-Centric Routing](/ontology-essentials/process-routing) - BFO-based AI routing
