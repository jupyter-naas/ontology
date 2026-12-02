import {createContext, useContext} from 'react';

/**
 * Term data of the current page (the `ontologyTerm` export of a generated
 * class or property page, see generator/templates/term_page.py), or null on
 * every other page.
 */
export const OntologyTermContext = createContext(null);

export function useOntologyTerm() {
  return useContext(OntologyTermContext);
}
