import React from 'react';
import OntologyGraph from '@site/src/components/OntologyGraph';

// The seven BFO buckets as a fixed-layout diagram (OntologyGraph
// layout="fixed"), arranged like the Nexus ontology view: the process (WHAT)
// and its temporal region (WHEN) on top, the five other buckets below.
//
//   <SevenBuckets />                 BFO classes (home page)
//   <SevenBuckets ontology="abi" />  ABI's mirror classes (/abi)
//
// ABI has no mirror of realizable entity (only role and disposition), so the
// WHY bucket stays on the BFO class in both versions.

// Bucket -> BFO class, ABI mirror class and a short definition (shown in the
// panel when a bucket is clicked).
const BUCKETS = {
  process: {
    tone: 'what',
    label: 'Process',
    bfo: ['process', 'BFO_0000015'],
    abi: ['process', 'abi:Process'],
    description: 'Something that happens and unfolds in time, with material entities taking part: a sale, a meeting, an agent answering.',
  },
  'temporal-region': {
    tone: 'when',
    label: 'Temporal Region',
    bfo: ['temporal-region', 'BFO_0000008'],
    abi: ['temporal-region', 'abi:TemporalRegion'],
    description: 'A part of time that a process occupies: an instant or an interval.',
  },
  'material-entity': {
    tone: 'who',
    label: 'Material Entity',
    bfo: ['material-entity', 'BFO_0000040'],
    abi: ['material-entity', 'abi:MaterialEntity'],
    description: 'A thing that has some portion of matter as part: a person, an organization, a device.',
  },
  site: {
    tone: 'where',
    label: 'Site',
    bfo: ['site', 'BFO_0000029'],
    abi: ['site', 'abi:Site'],
    description: 'A place bounded by material entities, where things are located and processes occur: an office, a room, a data center.',
  },
  gdc: {
    tone: 'howweknow',
    label: 'Generically Dependent Continuant',
    bfo: ['generically-dependent-continuant', 'BFO_0000031'],
    abi: ['generically-dependent-continuant', 'abi:GenericallyDependentContinuant'],
    description: 'Information that can be copied from one bearer to another: the content of a document, a record, a dataset.',
  },
  quality: {
    tone: 'howitis',
    label: 'Quality',
    bfo: ['quality', 'BFO_0000019'],
    abi: ['quality', 'abi:Quality'],
    description: 'A characteristic that inheres in a thing and is always exhibited: a color, a mass, a status.',
  },
  realizable: {
    tone: 'why',
    label: 'Realizable Entity',
    bfo: ['realizable-entity', 'BFO_0000017'],
    abi: null,
    description: 'What a thing can do or is for, realized in processes: a role, a disposition, a function.',
  },
};

// Layout: 5 columns of 200 px (zones 170 px wide, cards 150 px), two rows,
// shifted right by DX to leave room for the "has participant" loop.
const DX = 40;
const POSITIONS = {
  process: [210, 30],
  'temporal-region': [710, 30],
  'material-entity': [10, 230],
  site: [210, 230],
  gdc: [410, 230],
  quality: [610, 230],
  realizable: [810, 230],
};

const GROUPS = [
  {id: 'what', label: 'What · process', x: 0, y: 0, width: 570, height: 120},
  {id: 'when', label: 'When · temporal region', x: 600, y: 0, width: 370, height: 120},
  {id: 'who', label: 'Who · material entity', x: 0, y: 200, width: 170, height: 160},
  {id: 'where', label: 'Where · site', x: 200, y: 200, width: 170, height: 160},
  {id: 'howweknow', label: 'How we know · GDC', x: 400, y: 200, width: 170, height: 160},
  {id: 'howitis', label: 'How it is · quality', x: 600, y: 200, width: 170, height: 160},
  {id: 'why', label: 'Why · realizable', x: 800, y: 200, width: 170, height: 160},
].map((g) => ({...g, x: g.x + DX, tone: g.id}));

// The relations of the "BFO 7 Buckets" slide (Ontology Summer School, slide
// 29): six from the process, six between the continuants. Every edge end has
// its own port (side @ position along it) and enters the cards beside their
// zone title, so no two edges share a segment. The edges from the process
// leave it left to right in the order of their targets and run at stepped
// heights (`turnY`), the farthest one highest. Under the zones, the loops are
// nested (`loopY`, absolute, whatever the card heights). realizable -> GDC and
// material entity -> quality cross once, as on the slide: with this layout,
// one crossing can't be avoided.
const EDGES = [
  {source: 'process', target: 'temporal-region', label: 'occupies temporal region', from: 'right', to: 'left', labelAt: [465, 69]},
  {source: 'process', target: 'material-entity', label: 'has participant', from: 'left', to: 'left', offset: 22, labelAt: [72, 160]},
  {source: 'process', target: 'site', label: 'occurs in', from: 'bottom@0.6', to: 'top@0.6', labelAt: [300, 188]},
  {source: 'process', target: 'gdc', label: 'concretizes', from: 'bottom@0.73', to: 'top@0.9', turnY: 170, labelAt: [450, 170]},
  {source: 'process', target: 'quality', label: 'has participant', from: 'bottom@0.85', to: 'top@0.9', turnY: 156, labelAt: [640, 156]},
  {source: 'process', target: 'realizable', label: 'realizes', from: 'bottom@0.97', to: 'top@0.85', turnY: 142, labelAt: [860, 142]},
  {source: 'material-entity', target: 'site', label: 'located in', from: 'bottom@0.8', to: 'bottom@0.5', loopY: 375, labelAt: [207, 375]},
  {source: 'quality', target: 'gdc', label: 'concretizes', from: 'bottom@0.25', to: 'bottom@0.8', loopY: 380, labelAt: [588, 380]},
  {source: 'material-entity', target: 'gdc', label: 'is carrier of', from: 'bottom@0.6', to: 'bottom@0.3', loopY: 390, labelAt: [300, 390]},
  {source: 'realizable', target: 'gdc', label: 'concretizes', from: 'bottom@0.3', to: 'bottom@0.65', loopY: 400, labelAt: [780, 400]},
  {source: 'material-entity', target: 'quality', label: 'bearer of', from: 'bottom@0.4', to: 'bottom@0.6', loopY: 415, labelAt: [520, 415]},
  {source: 'material-entity', target: 'realizable', label: 'material basis of*', from: 'bottom@0.2', to: 'bottom@0.7', loopY: 430, labelAt: [760, 430]},
].map((e) => ({...e, labelAt: [e.labelAt[0] + DX, e.labelAt[1]]}));

const TITLE =
  'The seven buckets: a process, when and where it happens, who takes part, and the qualities, roles and records attached to them';

export default function SevenBuckets({ontology = 'bfo', title = TITLE}) {
  const nodes = Object.entries(BUCKETS).map(([id, bucket]) => {
    const own = ontology === 'abi' && bucket.abi;
    const [slug, detail] = own ? bucket.abi : bucket.bfo;
    const [x, y] = POSITIONS[id];
    return {
      id,
      group: bucket.tone,
      tone: bucket.tone,
      ontology: own ? 'abi' : 'bfo',
      url: `/${own ? 'abi' : 'bfo'}/${slug}`,
      label: bucket.label,
      details: [detail],
      description: bucket.description,
      x: x + DX,
      y,
      width: 150,
    };
  });
  return <OntologyGraph title={title} layout="fixed" groups={GROUPS} nodes={nodes} edges={EDGES} />;
}
