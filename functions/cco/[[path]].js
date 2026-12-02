// Legacy redirects for /cco/{Continuant,Occurrent}/... (ADR 0001, D6).
// site/static/_routes.json only routes those prefixes here; every other /cco/
// URL is a static page and never invokes this Function.

import map from "../../site/static/legacy-redirects.json";
import {handleLegacy} from "../_lib/legacy.js";

export const onRequest = (context) => handleLegacy(context, map);
