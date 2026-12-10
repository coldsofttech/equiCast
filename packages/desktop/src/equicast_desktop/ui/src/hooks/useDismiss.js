import { useEffect } from 'react';

/**
 * Closes a popover on a press outside `ref`, and on Escape unless `closeOnEscape` is false,
 * while `open`.
 *
 * @param {boolean} open
 * @param {import('react').RefObject<HTMLElement | null>} ref
 * @param {() => void} close
 * @param {{ closeOnEscape?: boolean }} [options]
 */
export function useDismiss(open, ref, close, { closeOnEscape = true } = {}) {
  useEffect(() => {
    if (!open) return undefined;
    /** @param {MouseEvent | KeyboardEvent} event */
    const dismiss = (event) => {
      const outside =
        event.type === 'mousedown' && !ref.current?.contains(/** @type {Node} */ (event.target));
      const escape =
        closeOnEscape && event.type === 'keydown' && 'key' in event && event.key === 'Escape';
      if (outside || escape) close();
    };
    document.addEventListener('mousedown', dismiss);
    document.addEventListener('keydown', dismiss);
    return () => {
      document.removeEventListener('mousedown', dismiss);
      document.removeEventListener('keydown', dismiss);
    };
  }, [open, ref, close, closeOnEscape]);
}
