import { useEffect, useRef } from 'react';

/**
 * Arrow-key navigation for a list of choices that sits under a search field.
 *
 * @param {{ symbol: string }[]} shown The choices on display, in order.
 * @param {string} selected The symbol currently chosen.
 * @param {(symbol: string) => void} choose Called with the symbol to select.
 * @returns {{ listRef: import('react').RefObject<HTMLUListElement | null>,
 *   onKeyDown: (event: import('react').KeyboardEvent) => void }}
 */
export function usePickerKeys(shown, selected, choose) {
  const listRef = useRef(null);

  // Keep the chosen row in view as the arrows move it.
  useEffect(() => {
    listRef.current?.querySelector('[aria-pressed="true"]')?.scrollIntoView?.({ block: 'nearest' });
  }, [selected]);

  /** @param {import('react').KeyboardEvent} event */
  function onKeyDown(event) {
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (!step || shown.length === 0) return;
    event.preventDefault();
    const at = shown.findIndex((item) => item.symbol === selected);
    const next = at === -1 ? (step === 1 ? 0 : shown.length - 1) : at + step;
    choose(shown[Math.min(Math.max(next, 0), shown.length - 1)].symbol);
  }

  return { listRef, onKeyDown };
}
