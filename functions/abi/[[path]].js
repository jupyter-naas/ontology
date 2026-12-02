// Legacy redirects for /abi/{Continuant,Occurrent}/... (ADR 0001, D6).
// site/static/_routes.json only routes those prefixes here; every other /abi/
// URL is a static page and never invokes this Function.
//
// Minimal placeholder shipped by #6 so that legacy /abi/{Continuant,Occurrent}/...
// URLs redirect. #14 owns this file and replaces it with IRI dereferencing (ADR
// 0001 D7), keeping the legacy lookup for those prefixes.

import map from "../../site/static/legacy-redirects.json";
import {handleLegacy} from "../_lib/legacy.js";

export const onRequest = (context) => handleLegacy(context, map);
