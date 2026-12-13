import { useEffect, useState } from 'react';

/** @param {string} query */
const read = (query) => window.matchMedia?.(query).matches ?? false;

/**
 * True while the media query matches; follows changes. False where `matchMedia` is missing.
 *
 * @param {string} query
 */
export function useMediaQuery(query) {
  const [matches, setMatches] = useState(() => read(query));
  useEffect(() => {
    const list = window.matchMedia?.(query);
    if (!list) return undefined;
    const update = () => setMatches(list.matches);
    update();
    list.addEventListener?.('change', update);
    return () => list.removeEventListener?.('change', update);
  }, [query]);
  return matches;
}
