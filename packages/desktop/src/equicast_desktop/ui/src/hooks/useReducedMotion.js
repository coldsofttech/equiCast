import { useMediaQuery } from './useMediaQuery.js';

/** True while the person has asked their system for less motion. */
export function useReducedMotion() {
  return useMediaQuery('(prefers-reduced-motion: reduce)');
}
