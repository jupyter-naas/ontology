---
sidebar_position: 1
slug: /
---

import OntologyGraph from '@site/src/components/OntologyGraph';

# Introduction

The **Naas Ontology** is a comprehensive semantic framework that systematically incorporates **Basic Formal Ontology (BFO)** and **Common Core Ontologies (CCO)**, extending them through domain-specific and application-level ontologies for AI-powered knowledge management.

## Ontological Architecture

The Naas Ontology follows a principled 4-level hierarchy based on ontological abstraction:

<OntologyGraph
  title="The four ontology levels, from BFO to the applications"
  groups={[
    {id: 'top', label: 'Top-Level'},
    {id: 'mid', label: 'Mid-Level'},
    {id: 'domain', label: 'Domain-Level'},
    {id: 'app', label: 'Application-Level'},
  ]}
  nodes={[
    {id: 'A', group: 'top', ontology: 'bfo', url: '/bfo', label: 'BFO - Basic Formal Ontology', details: ['bfo-core.ttl', 'owl.ttl']},
    {id: 'B', group: 'mid', ontology: 'cco', url: '/cco', label: 'CCO - Common Core Ontologies', details: ['AgentOntology.ttl', 'EventOntology.ttl', 'QualityOntology.ttl', 'ArtifactOntology.ttl']},
    {id: 'C', group: 'domain', ontology: 'abi', url: '/abi', label: 'Domain-Level Ontologies', details: ['AIAgentOntology.ttl', 'OrganizationOntology.ttl', 'CapabilityOntology.ttl', 'PersonOntology.ttl']},
    {id: 'D', group: 'app', ontology: 'applications', url: '/applications', label: 'Application-Level Ontologies', details: ['FoundryOntology.ttl', 'DataSourceOntology.ttl']},
  ]}
  edges={['A -> B', 'B -> C', 'C -> D']}
/>

## Core Principles

### 1. BFO Foundation
All concepts are grounded in Basic Formal Ontology's systematic categorization:

```turtle
@prefix bfo: <http://purl.obolibrary.org/obo/> .
@prefix abi: <http://ontology.naas.ai/abi/> .

# Everything starts with BFO Entity
bfo:BFO_0000001 a owl:Class ;
    rdfs:label "Entity"@en ;
    skos:definition "An entity is anything that exists or has existed or will exist"@en .
```

### 2. Systematic Extension
Each level builds systematically on the previous, maintaining ontological rigor:

- **BFO** provides the foundational categories
- **CCO** adds common-sense concepts
- **Domain** ontologies specify particular domains
- **Application** ontologies handle implementation details

### 3. Process-Centric AI Routing
The ontology enables intelligent routing based on BFO's process categorization rather than specific AI models.

## Modular AI Integration

Each AI module in the ABI system extends the core ontological framework:

<OntologyGraph
  title="Core ontology module and the ontologies of the AI modules"
  direction="LR"
  groups={[
    {id: 'core', label: 'Core Framework'},
    {id: 'ext', label: 'AI Module Extensions'},
    {id: 'mod', label: 'Module Ontologies'},
  ]}
  nodes={[
    {id: 'A', group: 'core', ontology: 'abi', badge: false, label: 'Core Ontology Module', details: ['ontology/ontologies/', 'top-level/, mid-level/', 'domain-level/, application-level/']},
    {id: 'B', group: 'ext', label: 'Claude Module'},
    {id: 'C', group: 'ext', label: 'Gemini Module'},
    {id: 'D', group: 'ext', label: 'Gemma Module'},
    {id: 'E', group: 'ext', label: 'Qwen Module'},
    {id: 'B1', group: 'mod', ontology: 'applications', badge: false, label: 'claude/ontologies/'},
    {id: 'C1', group: 'mod', ontology: 'applications', badge: false, label: 'gemini/ontologies/'},
    {id: 'D1', group: 'mod', ontology: 'applications', badge: false, label: 'gemma/ontologies/'},
    {id: 'E1', group: 'mod', ontology: 'applications', badge: false, label: 'qwen/ontologies/'},
  ]}
  edges={['A -> B', 'A -> C', 'A -> D', 'A -> E', 'B -> B1', 'C -> C1', 'D -> D1', 'E -> E1']}
/>

## Implementation in ABI

The Naas Ontology is operationalized through the **Agentic Brain Infrastructure (ABI)**:

### Ontology Engineering Agents
- **OntologyEngineerAgent** - BFO expert for ontology development
- **EntitytoSPARQLAgent** - Extract entities and generate SPARQL
- **KnowledgeGraphBuilderAgent** - Manage knowledge graphs

### Processing Infrastructure
- **Pipelines** - SPARQL operations, workflow management
- **Workflows** - Complex multi-step processes
- **Validation** - Ensure BFO compliance and consistency

## Next Steps

Explore each level of the ontological hierarchy:

1. **[Top-Level](/ontology-essentials/top-level)** - Understanding the 7 Buckets framework
2. **[Mid-Level](/ontology-essentials/mid-level)** - Common Core Ontologies integration
3. **[Domain-Level](/ontology-essentials/domain-level)** - AI Agent, Organization, and other domains
4. **[Application-Level](/ontology-essentials/application-level)** - Foundry integration and data sources
5. **[Process-Centric Routing](/ontology-essentials/process-routing)** - AI routing based on cognitive processes

---

*The Naas Ontology provides a principled foundation for AI-powered knowledge management, systematically building from formal ontological principles to practical implementation.*
