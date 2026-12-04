// /abi/* (ADR 0001 D6, D7): dereferenceable IRIs of the http://ontology.naas.ai/abi/
// namespace, legacy /abi/{Continuant,Occurrent}/... redirects, and the /abi/{slug}
// doc pages, which share the prefix.
//
// Lookup order: the exact, case-sensitive IRI path in iri-map.json (303 to the
// page or the RDF file, functions/_lib/iri.js); then legacy-redirects.json
// (301, functions/_lib/legacy.js; also serves renamed /abi/{slug} pages); then
// context.next(), the static page or the 404 page.

import map from "../../site/static/legacy-redirects.json";
import {handleIri} from "../_lib/iri.js";
import {legacyRedirect} from "../_lib/legacy.js";

export const onRequest = (context) => handleIri(context, ({request}) => legacyRedirect(request, map));
