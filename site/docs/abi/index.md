---
title: ABI Overview
sidebar_label: ABI Overview
sidebar_position: 1
---

import OntologyGraph from '@site/src/components/OntologyGraph';

# Agentic Brain Infrastructure (ABI)

**ABI** provides AI-specific ontological concepts that extend BFO and CCO for artificial intelligence systems, agents, and workflows.

## ABI Architecture

ABI extends the ontological hierarchy with AI-focused concepts:

<OntologyGraph
  title="ABI extensions on top of BFO and CCO"
  groups={[
    {id: 'f', label: 'Foundation Layers'},
    {id: 'abi', label: 'ABI AI Extensions'},
    {id: 'impl', label: 'Implementation'},
  ]}
  nodes={[
    {id: 'BFO', group: 'f', ontology: 'bfo', url: '/bfo', label: 'BFO Foundation'},
    {id: 'CCO', group: 'f', ontology: 'cco', url: '/cco', label: 'CCO Mid-Level'},
    {id: 'ABI', group: 'abi', ontology: 'abi', label: 'ABI Framework'},
    {id: 'Agent', group: 'abi', ontology: 'abi', label: 'AI Agent Concepts'},
    {id: 'Workflow', group: 'abi', ontology: 'abi', label: 'Workflow & Process'},
    {id: 'Trigger', group: 'abi', ontology: 'abi', label: 'Event & Trigger'},
    {id: 'Event', group: 'abi', ontology: 'abi', label: 'AI Event Handling'},
    {id: 'System', group: 'impl', label: 'AI Systems'},
    {id: 'Routing', group: 'impl', url: '/ontology-essentials/process-routing', label: 'Process-Centric Routing'},
    {id: 'Knowledge', group: 'impl', label: 'Knowledge Graphs'},
  ]}
  edges={[
    'BFO -> CCO', 'CCO -> ABI', 'ABI -> Agent', 'ABI -> Workflow', 'ABI -> Trigger', 'ABI -> Event',
    'Agent -> System', 'Workflow -> Routing', 'Event -> Knowledge',
  ]}
/>

## Domain-Level Ontologies

- **[AIAgent](/abi/AIAgent)** - AI systems, agents, model instances, and capabilities
- **[Capability](/abi/Capability)** - Cognitive capabilities following Smith & Beverley framework
- **[Message](/abi/Message)** - Communication processes and messaging roles (BFO-based)
- **[Offering](/abi/Offering)** - Products, services, solutions, and market segments
- **[Organization](/abi/Organization)** - Commercial entities, strategic alliances, and partnerships
- **[Person](/abi/Person)** - Individual persons, skills, and professional relationships

## Process-Level Ontologies

- **[Templatable SPARQL](/abi/SparqlQueries)** - Query templates and intent mapping system

## Key Features

### Process-Centric Routing
ABI enables intelligent agent selection based on cognitive processes rather than specific AI models.

### Ontological Grounding
All AI concepts are systematically grounded in BFO categories for consistency and interoperability.

### Modular Architecture
Each AI module extends the core framework with specialized capabilities.

## See Also

- [Applications](/applications) - Specific application integrations extending ABI concepts
- [Ontology Essentials - Domain-Level](/ontology-essentials/domain-level) - Detailed ABI implementation
- [Process-Centric Routing](/ontology-essentials/process-routing) - AI routing based on cognitive processes
- [CCO Extensions](/cco) - Mid-level concepts that ABI extends
