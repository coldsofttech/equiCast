import { useEffect, useRef } from 'react';

/**
 * Calls `handler` on a document keydown while `enabled`. `key` is an `event.key` value such as
 * 'Escape', or a function that decides from the event (for shortcuts with modifiers).
 *
 * @param {string | ((event: KeyboardEvent) => boolean)} key
 * @param {(event: KeyboardEvent) => void} handler
 * @param {boolean} [enabled]
 */
export function useKeyDown(key, handler, enabled = true) {
  const latest = useRef(handler);
  useEffect(() => {
    latest.current = handler;
  });
  useEffect(() => {
    if (!enabled) return undefined;
    /** @param {KeyboardEvent} event */
    const onKeyDown = (event) => {
      const wanted = typeof key === 'function' ? key(event) : event.key === key;
      if (wanted) latest.current(event);
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [key, enabled]);
}
