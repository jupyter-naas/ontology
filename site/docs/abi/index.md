---
title: ABI Overview
sidebar_label: ABI Overview
sidebar_position: 1
---

import OntologyGraph from '@site/src/components/OntologyGraph';
import SevenBuckets from '@site/src/components/SevenBuckets';

# Agentic Brain Infrastructure (ABI)

**ABI** (Agentic Brain Infrastructure) is the open-source framework by Naas for building AI agents on top of a knowledge graph. Its ontology, documented in this section, is what ABI's agents read and write: the classes and properties of the `http://ontology.naas.ai/abi/` namespace (and of the Nexus platform, `http://ontology.naas.ai/nexus/`), declared in the `naas-abi` and `naas-abi-core` packages. Every ABI class is placed under [BFO](/bfo) and, where one fits, a [CCO](/cco) class.

## ABI on top of BFO and CCO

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

## What the ABI ontology covers

### The seven buckets

ABI declares one mirror class per BFO bucket, each equivalent to its BFO class, so that ABI models can be written in the `abi:` namespace: [material entity](/abi/material-entity), [site](/abi/site), [temporal region](/abi/temporal-region), [temporal instant](/abi/temporal-instant), [quality](/abi/quality), [role](/abi/role), [disposition](/abi/disposition), [process](/abi/process) and [generically dependent continuant](/abi/generically-dependent-continuant). The usual relations come with them: [has participant](/abi/has-participant), [occurs in](/abi/occurs-in-97dd3b), [realizes](/abi/realizes-3e27cb), [inheres in](/abi/inheres-in), [occupies temporal region](/abi/occupies-temporal-region).

<SevenBuckets
  ontology="abi"
  title="ABI's seven buckets: its mirror classes of the BFO buckets (realizable entity stays BFO's: ABI mirrors role and disposition) and the relations between them"
/>

### People, organizations and places

- [Person](/abi/person) and [Organization](/abi/organization), equivalent to their CCO counterparts.
- [Geospatial region](/abi/geospatial-region) and its subclasses ([country](/abi/country-class), [city](/abi/city), [continent](/abi/continent)), [geospatial location](/abi/geospatial-location), [address](/abi/address).
- [Offering](/abi/offering), [product](/abi/product), [service](/abi/service), [market segment](/abi/market-segment).
- [Document content entity](/abi/document-content-entity) and [data source](/abi/data-source).

### The Nexus platform

The Nexus ontology describes ABI's own platform: [agents](/abi/agent), [AI models](/abi/ai-model), [workspaces](/abi/workspace), [conversations](/abi/conversation), [organizations](/abi/nexus-organization) and [servers](/abi/server), plus the platform actions on them ([create workspace](/abi/create-workspace), [add user to workspace](/abi/add-user-to-workspace)...).

### Events and queries

- Every event ABI's services record is a [log process](/abi/log-process): triple store events such as [TriplesInserted](/abi/triplesinserted), agent events such as [AgentRouted](/abi/agentrouted), and events of the vector store, bus, cache, key-value store, secrets, e-mail and object storage services.
- A [templatable SPARQL query](/abi/templatable-sparql-query) is a stored query with an intent description and [query arguments](/abi/query-argument). Agents pick one from the user's question and fill in its arguments.

### Process ledger (draft)

The [ABI process specification](/abi/abi-process-specification) and [ABI process step](/abi/abi-process-step) classes, and the ledger process types around them, describe proposed processes. Their definitions mark them as a simulated ledger hypothesis that has not been validated with ABI.

## FAQ

### What is the difference between ABI and Applications?

This section holds the core ABI ontology, declared in the `naas-abi` and `naas-abi-core` packages. [Applications](/applications) holds the ontologies of the `naas-abi-marketplace` modules: domains such as people, organizations and personnel, and integrations such as LinkedIn, GitHub or X.

### Why do some ABI pages have a slug suffix, like `/abi/occurs-in-97dd3b`?

When two terms of the same section would get the same URL (same label), the generator tells them apart with a suffix: `-class` or `-property`, the module name, or a short hash of the IRI. Once published, a URL does not change.

### Why are some ABI pages not indexed by search engines?

A term without a definition, that no other ABI file uses, has only a label and a table of properties. Its page carries `noindex, follow` until the definition is written in the ABI repository.

## See also

- [Applications](/applications): marketplace modules built on ABI.
- [Domain-level ontologies](/ontology-essentials/domain-level): how ABI models a domain.
- [Process-centric routing](/ontology-essentials/process-routing): AI routing based on cognitive processes.
- [Common Core Ontologies](/cco): the mid-level classes ABI extends.

## Learn more on docs.naas.ai

import RelatedDocs from '@site/src/components/RelatedDocs';

<RelatedDocs />
