---
title: Applications Overview
sidebar_label: Applications Overview
sidebar_position: 1
---

import OntologyGraph from '@site/src/components/OntologyGraph';

# Applications

**Applications** are the ontologies of the ABI marketplace (the `naas-abi-marketplace` package): the domain modules that model people, organizations and personnel, and the integrations that turn data from LinkedIn, GitHub, X, PubMed, arXiv or PowerPoint into a knowledge graph. They build on the [ABI](/abi) core classes, which themselves build on [CCO](/cco) and [BFO](/bfo).

:::note
Application ontologies change more often than the core: they follow the marketplace modules, which are added and reworked as integrations evolve.
:::

## Modules

### Domains

- **People**: a person's history as acts. [Act of working](/applications/act-of-working), [act of studying](/applications/act-of-studying), [act of certification](/applications/act-of-certification), [occupation role](/applications/occupation-role), [skill](/applications/skill), [language capability](/applications/language-capability), [certification](/applications/certification), [profile document](/applications/profile-document).
- **Organizations**: alliances and restructurings between organizations. [Strategic alliance](/applications/strategic-alliance), [act of partnership](/applications/act-of-partnership), [joint venture](/applications/joint-venture), [act of organizational acquisition](/applications/act-of-organizational-acquisition), [act of organizational merger](/applications/act-of-organizational-merger), [organizational agreement role](/applications/organizational-agreement-role), [industry](/applications/industry), [brand](/applications/brand).
- **Personnel**: employment as an organization records it. [Act of employment](/applications/act-of-employment), [employee role](/applications/employee-role), [employment contract](/applications/employment-contract), [job position](/applications/job-position), [remuneration](/applications/remuneration).
- **Document**: [document](/applications/document), [file](/applications/file), [chunk](/applications/chunk).

### Integrations

- **LinkedIn**: [LinkedIn profile](/applications/linkedin-profile), [LinkedIn profile page](/applications/linkedin-profile-page), [LinkedIn position](/applications/linkedin-position), [act of connection](/applications/act-of-connection), [connections export file](/applications/connections-export-file).
- **GitHub**: [GitHub repository](/applications/github-repository), [GitHub issue](/applications/github-issue), [GitHub pull request](/applications/github-pull-request), [GitHub user](/applications/github-user).
- **X (Twitter)**: [tweet](/applications/tweet), [X user](/applications/x-user), [tweet public metrics](/applications/tweet-public-metrics), [search recent tweets](/applications/search-recent-tweets).
- **PubMed** and **arXiv**: [PubMed paper](/applications/pubmed-paper), [journal](/applications/journal), [arXiv paper](/applications/arxiv-paper), [arXiv author](/applications/arxiv-author).
- **PowerPoint**: [PowerPoint presentation](/applications/powerpoint-presentation), [slide](/applications/slide), [shape](/applications/shape).
- **Google Search**: [act of searching in Google](/applications/act-of-searching-in-google).

## Architecture

<OntologyGraph
  title="Application ontologies on top of the foundation and domain levels"
  groups={[
    {id: 'f', label: 'Foundation'},
    {id: 'dom', label: 'Domain Level'},
    {id: 'app', label: 'Application Level'},
  ]}
  nodes={[
    {id: 'BFO', group: 'f', ontology: 'bfo', url: '/bfo', label: 'BFO - Basic Formal Ontology'},
    {id: 'CCO', group: 'f', ontology: 'cco', url: '/cco', label: 'CCO - Common Core Ontologies'},
    {id: 'ABI', group: 'dom', ontology: 'abi', url: '/abi', label: 'ABI - Domain Concepts'},
    {id: 'Agent', group: 'dom', ontology: 'abi', label: 'AI Agent'},
    {id: 'Message', group: 'dom', ontology: 'abi', label: 'Message'},
    {id: 'Org', group: 'dom', ontology: 'abi', label: 'Organization'},
    {id: 'Apps', group: 'app', ontology: 'applications', label: 'Applications'},
    {id: 'LinkedIn', group: 'app', ontology: 'applications', label: 'LinkedIn'},
    {id: 'Office', group: 'app', ontology: 'applications', label: 'Microsoft Office'},
    {id: 'OpenAI', group: 'app', ontology: 'applications', label: 'OpenAI'},
    {id: 'LangChain', group: 'app', ontology: 'applications', label: 'LangChain'},
  ]}
  edges={[
    'BFO -> CCO', 'CCO -> ABI', 'ABI -> Agent', 'ABI -> Message', 'ABI -> Org', 'ABI -> Apps',
    'Apps -> LinkedIn', 'Apps -> Office', 'Apps -> OpenAI', 'Apps -> LangChain',
  ]}
/>

## How an application ontology is built

Each module models its data with the seven BFO buckets. The people module, for example, describes a job as an [act of working](/applications/act-of-working) (WHAT) of a [person](/abi/person) (WHO) for an [organization](/abi/organization), at a [site](/abi/site) (WHERE), over a [temporal region](/abi/temporal-region) (WHEN), realizing an [occupation role](/applications/occupation-role) (WHY), developing a [skill](/applications/skill) (HOW IT IS), and read from a [profile document](/applications/profile-document) (HOW WE KNOW). Integrations follow the same rule: a [tweet](/applications/tweet) is information (a generically dependent continuant) and its author an [X user](/applications/x-user) account.

Modules also ship SPARQL queries with an intent description, which agents use to answer questions. The "Used in ABI" section of a page lists the queries and processes that use the term.

## FAQ

### Why do some slugs end with the module name, like `/applications/has-skill-people`?

Several modules can declare a term with the same label. The generator then adds the module name to the URL to keep them apart, and the URL stays the same afterwards.

### Where do these pages come from?

From the `.ttl` files of the `naas-abi-marketplace` package, at the ABI revision this site was built from. Each page links to its source file.

### Are the AI model modules (ChatGPT, Gemini, Mistral...) here?

No. Their ontology files describe individual models (one entry per model version) and declare no classes or properties, so there is no term page to generate. The Nexus platform's own [AI model](/abi/ai-model) class is in the ABI section.

## See also

- [ABI](/abi): the core classes the modules extend.
- [Application-level ontologies](/ontology-essentials/application-level): how application ontologies are designed.
- [Design patterns](/category/design-patterns): reusable modeling patterns.

## Learn more on docs.naas.ai

import RelatedDocs from '@site/src/components/RelatedDocs';

<RelatedDocs />
