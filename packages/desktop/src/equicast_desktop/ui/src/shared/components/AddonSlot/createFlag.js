/**
 * An on/off value outside React, for an effect to set and a component to follow with
 * `useSyncExternalStore`.
 */
export function createFlag() {
  let value = false;
  const listeners = new Set();
  return {
    get: () => value,
    /** @param {boolean} next */
    set(next) {
      if (next === value) return;
      value = next;
      listeners.forEach((listener) => listener());
    },
    /** @param {() => void} listener */
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}
