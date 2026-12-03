---
sidebar_position: 1
slug: /
---

import OntologyGraph from '@site/src/components/OntologyGraph';

# Introduction

The **Naas Ontology** is the vocabulary of [ABI](/abi), the Agentic Brain Infrastructure: the classes and relations ABI's agents use to store and query knowledge. It reuses two standard ontologies, **Basic Formal Ontology (BFO)** and the **Common Core Ontologies (CCO)**, and extends them with ABI's own classes and with the ontologies of the ABI marketplace modules.

This site documents every class and property of those ontologies, one page per term, generated from the `.ttl` files of the [ABI repository](https://github.com/jupyter-naas/abi). Each page gives the term's IRI, definition, place in the hierarchy and properties, and lists the ABI files that use it.

## Four levels

The ontology is organized in four levels, from the most general to the most specific:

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

- **[BFO](/bfo)**, the top level: the most general categories, such as [process](/bfo/process), [quality](/bfo/quality), [role](/bfo/role) and [generically dependent continuant](/bfo/generically-dependent-continuant) (information).
- **[CCO](/cco)**, the mid level: classes shared across domains, such as [person](/cco/person), [organization](/cco/organization), [planned act](/cco/planned-act) and [information content entity](/cco/information-content-entity).
- **[ABI](/abi)**, the domain level: ABI's own classes, from [person](/abi/person) and [organization](/abi/organization) to the [agents](/abi/agent) and [workspaces](/abi/workspace) of its platform.
- **[Applications](/applications)**, the application level: the marketplace modules, such as people ([act of working](/applications/act-of-working)), organizations ([strategic alliance](/applications/strategic-alliance)) or X ([tweet](/applications/tweet)).

## Core principles

### 1. Everything is grounded in BFO

Every class is, directly or through its parents, a subclass of a BFO class. That is what lets ABI combine data from different modules: a LinkedIn position, a GitHub pull request and an employment contract are all placed in the same small set of categories.

```turtle
@prefix obo: <http://purl.obolibrary.org/obo/> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix abi: <http://ontology.naas.ai/abi/> .

# ABI's process class is the BFO process class (BFO_0000015).
abi:Process a owl:Class ;
    owl:equivalentClass obo:BFO_0000015 .
```

### 2. Seven questions, seven buckets

ABI models answer seven questions with seven BFO categories: WHO/WHAT (material entity), WHERE (site), WHEN (temporal region), HOW IT IS (quality), WHY (role, disposition), HOW IT HAPPENS (process) and HOW WE KNOW (information). The [top-level page](/ontology-essentials/top-level) explains each one.

### 3. Each level only extends the one above

BFO provides the categories, CCO the common concepts, ABI the concepts of its platform and domains, and application ontologies the details of one source or integration. A level does not change the meaning of the terms above it; it adds subclasses, properties and axioms.

### 4. Processes drive the routing

Because ABI models work as BFO processes, it can route a request by the kind of process it asks for rather than by a specific AI model. See [process-centric routing](/ontology-essentials/process-routing).

## Modular AI integration

Each ABI module ships its own ontology files next to its code:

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

## How ABI uses the ontology

- **Knowledge graph.** ABI loads these ontologies and the data built on them into its triple store, and queries them with SPARQL.
- **Queries for agents.** Modules ship [templatable SPARQL queries](/abi/templatable-sparql-query): stored queries with an intent description, which an agent picks and fills in from a user's question.
- **Events.** What ABI's services do (triples inserted, an agent routed a conversation, a secret set) is recorded as events, all subclasses of [log process](/abi/log-process).

## Next steps

1. **[Top-level](/ontology-essentials/top-level)**: BFO and the seven buckets.
2. **[Mid-level](/ontology-essentials/mid-level)**: how ABI uses the Common Core Ontologies.
3. **[Domain-level](/ontology-essentials/domain-level)**: ABI's domain ontologies.
4. **[Application-level](/ontology-essentials/application-level)**: ontologies of integrations and data sources.
5. **[Process-centric routing](/ontology-essentials/process-routing)**: routing AI work by process type.

## Learn more on docs.naas.ai

import RelatedDocs from '@site/src/components/RelatedDocs';

<RelatedDocs />
