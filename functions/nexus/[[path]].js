// /nexus/* (ADR 0001 D7): dereferenceable IRIs of the http://ontology.naas.ai/nexus/
// namespace. No pages live under /nexus/: an IRI found in iri-map.json answers a
// 303 (functions/_lib/iri.js), anything else falls through to the 404 page.

import {handleIri} from "../_lib/iri.js";

export const onRequest = (context) => handleIri(context);
