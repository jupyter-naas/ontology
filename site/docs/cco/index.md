---
title: CCO Overview
sidebar_label: CCO Overview
sidebar_position: 1
---

import OntologyGraph from '@site/src/components/OntologyGraph';

# Common Core Ontologies (CCO)

The **Common Core Ontologies (CCO)** are a set of mid-level ontologies built on [BFO](/bfo). Where BFO says "process" or "role", CCO says "act of employment", "occupation role", "organization" or "email address": classes general enough to be shared across domains. ABI ships CCO 2.0 (release 2024-11-06) as eleven modules in its `naas-abi-core` package, and reuses its classes directly: an ABI person is a CCO [person](/cco/person), an ABI organization a CCO [organization](/cco/organization).

CCO identifies its terms with opaque IRIs such as `https://www.commoncoreontologies.org/ont00001262` (Person). Each page shows the IRI, the definition, the hierarchy and the properties of the term.

## CCO modules

<OntologyGraph
  title="CCO modules on top of BFO"
  groups={[
    {id: 'f', label: 'Foundation'},
    {id: 'cco', label: 'Common Core Ontologies'},
  ]}
  nodes={[
    {id: 'BFO', group: 'f', ontology: 'bfo', url: '/bfo', label: 'BFO Foundation'},
    {id: 'CCO', group: 'cco', ontology: 'cco', label: 'CCO Framework'},
    {id: 'Agent', group: 'cco', ontology: 'cco', label: 'Agent Ontology', details: ['Agents & Organizations']},
    {id: 'Event', group: 'cco', ontology: 'cco', label: 'Event Ontology', details: ['Acts & Processes']},
    {id: 'Quality', group: 'cco', ontology: 'cco', label: 'Quality Ontology', details: ['Measurements & Units']},
    {id: 'Artifact', group: 'cco', ontology: 'cco', label: 'Artifact Ontology', details: ['Systems & Components']},
    {id: 'Info', group: 'cco', ontology: 'cco', label: 'Information Ontology', details: ['Documents & Data']},
  ]}
  edges={['BFO -> CCO', 'CCO -> Agent', 'CCO -> Event', 'CCO -> Quality', 'CCO -> Artifact', 'CCO -> Info']}
/>

The modules are Agent, Event, Information Entity, Quality, Artifact, Facility, Geospatial, Time, Units of Measure, Currency Unit and Extended Relation. Artifact and Event are the largest.

## Key classes

### Agents and organizations

- [Agent](/cco/agent), [Person](/cco/person), [Group of Agents](/cco/group-of-agents), [Organization](/cco/organization)
- [Commercial Organization](/cco/commercial-organization), [Educational Organization](/cco/educational-organization), [Government Organization](/cco/government-organization)
- [Occupation Role](/cco/occupation-role), [Organization Member Role](/cco/organization-member-role), [Agent Capability](/cco/agent-capability)

### Acts

- [Act](/cco/act), [Planned Act](/cco/planned-act), [Social Act](/cco/social-act), [Act of Communication](/cco/act-of-communication)
- [Act of Association](/cco/act-of-association), [Act of Employment](/cco/act-of-employment), [Act of Purchasing](/cco/act-of-purchasing), [Act of Ownership](/cco/act-of-ownership)

### Information

- [Information Content Entity](/cco/information-content-entity), [Descriptive Information Content Entity](/cco/descriptive-information-content-entity), [Designative Information Content Entity](/cco/designative-information-content-entity), [Measurement Information Content Entity](/cco/measurement-information-content-entity)
- [Information Bearing Entity](/cco/information-bearing-entity), [Plan](/cco/plan), [Objective](/cco/objective), [Language](/cco/language)
- Relations: [is about](/cco/is-about), [designated by](/cco/designated-by), [described by](/cco/described-by)

### Artifacts, facilities and places

- [Material Artifact](/cco/material-artifact), [Artifact Function](/cco/artifact-function), [Computer](/cco/computer), [Sensor](/cco/sensor), [Vehicle](/cco/vehicle)
- [Facility](/cco/facility), [Office Building](/cco/office-building), [Educational Facility](/cco/educational-facility)
- [Geospatial Region](/cco/geospatial-region), [City](/cco/city), [Day](/cco/day)

## FAQ

### How does ABI use CCO?

ABI imports CCO and uses its classes as parents or as is. For example, an ABI [act of working](/applications/act-of-working) is a CCO [planned act](/cco/planned-act), ABI's [person](/abi/person) is equivalent to CCO [person](/cco/person), and the people module places workers in a CCO [office building](/cco/office-building). The "Used in ABI" section of a CCO page lists the ABI files that reference the term.

### Why are most CCO pages not indexed by search engines?

CCO has far more classes than ABI uses. A CCO page whose term no ABI file references (outside BFO and CCO) only repeats the official CCO definition, so it carries `noindex, follow`: search engines skip it but follow its links, and it is left out of the sitemap. The page stays on the site for navigation, and becomes indexed as soon as ABI starts using the term.

### Where do the CCO definitions come from?

From the CCO `.ttl` files in the ABI repository, at the revision this site was built from. The source link on each page points to the exact file.

## See also

- [Mid-level ontology](/ontology-essentials/mid-level): how ABI applies CCO.
- [Basic Formal Ontology](/bfo): the top-level classes CCO extends.
- [ABI](/abi): the classes ABI adds on top of CCO.

## Learn more on docs.naas.ai

import RelatedDocs from '@site/src/components/RelatedDocs';

<RelatedDocs />
