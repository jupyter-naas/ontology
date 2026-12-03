// See index.js. Drop-in for `@docusaurus/ComponentCreator` that builds the
// route's react-loadable component on first use instead of when routes.js is
// evaluated. Docusaurus preloads the matched routes (server and client)
// before rendering, through `component.preload()`, so the page renders from
// loaded chunks exactly as before.
import React from 'react';
import ComponentCreator from '@docusaurus/core/lib/client/exports/ComponentCreator';

export default function LazyComponentCreator(path, hash) {
  let component = null;
  const get = () => {
    component ??= ComponentCreator(path, hash);
    return component;
  };
  function RouteComponent(props) {
    const Component = get();
    return <Component {...props} />;
  }
  RouteComponent.preload = () => get().preload();
  return RouteComponent;
}
