---
sidebar_position: 1
slug: /
---

import OntologyGraph from '@site/src/components/OntologyGraph';
import OntologyLayers from '@site/src/components/OntologyLayers';
import SevenBuckets from '@site/src/components/SevenBuckets';

# Introduction

The **Naas Ontology** is the vocabulary of [ABI](/abi), the Agentic Brain Infrastructure: the classes and relations ABI's agents use to store and query knowledge. It reuses two standard ontologies, **Basic Formal Ontology (BFO)** and the **Common Core Ontologies (CCO)**, and extends them with ABI's own classes and with the ontologies of the ABI marketplace modules.

This site documents every class and property of those ontologies, one page per term, generated from the `.ttl` files of the [ABI repository](https://github.com/jupyter-naas/abi). Each page gives the term's IRI, definition, place in the hierarchy and properties, and lists the ABI files that use it.

## Four levels

The ontology is organized in four levels, from the most general to the most specific:

<OntologyLayers
  title="The four ontology levels, from BFO to the applications. Each level extends the one above it."
  layers={[
    {level: 'Top-Level', levelUrl: '/ontology-essentials/top-level', ontology: 'bfo', url: '/bfo', label: 'BFO - Basic Formal Ontology', description: 'The most general categories: process, quality, role, information.', details: ['bfo-core.ttl', 'owl.ttl']},
    {level: 'Mid-Level', levelUrl: '/ontology-essentials/mid-level', ontology: 'cco', url: '/cco', label: 'CCO - Common Core Ontologies', description: 'Concepts shared across domains: person, organization, planned act.', details: ['AgentOntology.ttl', 'EventOntology.ttl', 'QualityOntology.ttl', 'ArtifactOntology.ttl']},
    {level: 'Domain-Level', levelUrl: '/ontology-essentials/domain-level', ontology: 'abi', url: '/abi', label: 'Domain-Level Ontologies', description: "ABI's own classes: agents, workspaces, people, organizations.", details: ['AIAgentOntology.ttl', 'OrganizationOntology.ttl', 'CapabilityOntology.ttl', 'PersonOntology.ttl']},
    {level: 'Application-Level', levelUrl: '/ontology-essentials/application-level', ontology: 'applications', url: '/applications', label: 'Application-Level Ontologies', description: 'The marketplace modules: one source or integration each.', details: ['FoundryOntology.ttl', 'DataSourceOntology.ttl']},
  ]}
/>

- **[BFO](/bfo)**, the top level: the most general categories, such as [process](/bfo/process), [quality](/bfo/quality), [role](/bfo/role) and [generically dependent continuant](/bfo/generically-dependent-continuant) (information).
- **[CCO](/cco)**, the mid level: classes shared across domains, such as [person](/cco/person), [organization](/cco/organization), [planned act](/cco/planned-act) and [information content entity](/cco/information-content-entity).
- **[ABI](/abi)**, the domain level: ABI's own classes, from [person](/abi/person) and [organization](/abi/organization) to the [agents](/abi/agent) and [workspaces](/abi/workspace) of its platform.
- **[Applications](/applications)**, the application level: the marketplace modules, such as people ([act of working](/applications/act-of-working)), organizations ([strategic alliance](/applications/strategic-alliance)) or X ([tweet](/applications/tweet)).

## Core principles

### 1. Everything is grounded in BFO

Every class is, directly or through its parents, a subclass of a BFO class. That is what lets ABI combine data from different modules: a LinkedIn position, a GitHub pull request and an employment contract are all placed in the same small set of categories.

BFO provides the categories, CCO the common concepts, ABI the concepts of its platform and domains, and application ontologies the details of one source or integration. A level does not change the meaning of the terms above it; it adds subclasses, properties and axioms.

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

ABI models describe anything by answering seven questions, each with one BFO category:

- **WHO**: the things and agents that take part, a [material entity](/bfo/material-entity) such as a person, an organization or a server.
- **WHAT**: what happens, a [process](/bfo/process) such as a sale, a meeting or an agent's answer.
- **WHEN**: the time it takes, a [temporal region](/bfo/temporal-region): an instant or an interval.
- **WHERE**: the place it happens or things are located, a [site](/bfo/site) such as an office, a region or a cloud zone.
- **HOW IT IS**: the characteristics of a thing, a [quality](/bfo/quality) such as a size, a status or a color.
- **WHY**: what a thing can do or is for, a [realizable entity](/bfo/realizable-entity): a [role](/bfo/role), a [disposition](/bfo/disposition) or a [function](/bfo/function).
- **HOW WE KNOW**: the information about all of these, a [generically dependent continuant](/bfo/generically-dependent-continuant) such as a document, a record or a dataset.

The [top-level page](/ontology-essentials/top-level) explains each one with examples.

### 3. Processes drive the routing

Because ABI models work as BFO processes, it can route a request by the kind of process it asks for rather than by a specific AI model. See [process-centric routing](/ontology-essentials/process-routing).

The process is the hub of the seven buckets: material entities and qualities take part in it (who, how it is), it occupies a temporal region (when), occurs in a site (where), realizes roles and dispositions (why) and concretizes information (how we know). Click a bucket to see its relations.

<SevenBuckets />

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
