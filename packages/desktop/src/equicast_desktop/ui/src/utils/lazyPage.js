import { lazy } from 'react';

/**
 * A page loaded the first time its route opens, from a module with a named export.
 *
 * @template {string} Name
 * @param {() => Promise<Record<Name, import('react').ComponentType<any>>>} load
 * @param {Name} name The page's export.
 */
export function lazyPage(load, name) {
  return lazy(() => load().then((module) => ({ default: Reflect.get(module, name) })));
}
