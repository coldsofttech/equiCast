import { useState } from 'react';
import { useLocation, useNavigationType } from 'react-router-dom';

/**
 * Whether there is a page to go back or forward to. The browser does not say, so this keeps its
 * own list of the pages seen since it mounted, which also stops Back at the first of them.
 *
 * @returns {{ canGoBack: boolean, canGoForward: boolean }}
 */
export function useHistoryArrows() {
  const { key } = useLocation();
  const type = useNavigationType();
  const [trail, setTrail] = useState(() => ({ keys: [key], index: 0 }));

  // Adjusted during render, so the arrows never lag behind the page.
  if (trail.keys[trail.index] !== key) setTrail(follow(trail, key, type));

  return { canGoBack: trail.index > 0, canGoForward: trail.index < trail.keys.length - 1 };
}

/**
 * @param {{ keys: string[], index: number }} trail
 * @param {string} key The page now shown.
 * @param {string} type How it was reached: `PUSH`, `REPLACE` or `POP`.
 */
function follow({ keys, index }, key, type) {
  if (type === 'PUSH') return { keys: [...keys.slice(0, index + 1), key], index: index + 1 };
  if (type === 'REPLACE') return { keys: keys.with(index, key), index };
  const seen = keys.indexOf(key);
  return seen === -1 ? { keys: [key], index: 0 } : { keys, index: seen };
}
