// A list the user puts in order, by dragging or with the arrow keys.
import { useLayoutEffect, useRef, useState } from 'react';

/**
 * Shows a new order at once and saves it in the background. If saving fails the previous order
 * comes back. The new order is dropped once `items` themselves change.
 *
 * @template T
 * @param {T[]} items In their saved order.
 * @param {(item: T) => string | number} keyOf
 * @param {(keys: any[]) => Promise<unknown>} save Given every key in the new order.
 * @param {(message: string) => void} onError
 * @param {(item: T) => string} [nameOf] What an item is called when its move is announced.
 */
export function useDragOrder(items, keyOf, save, onError, nameOf) {
  const server = items.map(keyOf).join('\n');
  const [moved, setMoved] = useState(
    /** @type {{ base: string, keys: (string | number)[] } | null} */ (null),
  );
  const [announcement, setAnnouncement] = useState('');
  const dragged = useRef(/** @type {string | number | null} */ (null));
  // Saves go one after another, so that an earlier one cannot overwrite a later one.
  const queue = useRef(Promise.resolve());
  // The handle to focus again after an arrow key moved its row.
  const refocus = useRef(/** @type {HTMLElement | null} */ (null));

  const ordered =
    moved?.base === server
      ? [...items].sort((a, b) => moved.keys.indexOf(keyOf(a)) - moved.keys.indexOf(keyOf(b)))
      : items;

  useLayoutEffect(() => {
    refocus.current?.focus();
    refocus.current = null;
  }, [moved]);

  /** Moves the item `key` to where `target` is. @param {string | number} key */
  function move(key, /** @type {string | number | undefined} */ target) {
    const keys = ordered.map(keyOf);
    const from = keys.indexOf(key);
    const to = target === undefined ? -1 : keys.indexOf(target);
    if (from < 0 || to < 0 || from === to) return;
    keys.splice(to, 0, ...keys.splice(from, 1));
    setMoved({ base: server, keys });
    const name = nameOf ? nameOf(ordered.at(from)) : key;
    setAnnouncement(`${name} moved to position ${to + 1} of ${keys.length}`);
    queue.current = queue.current
      .then(() => save(keys))
      .then(() => onError(''))
      .catch((err) => {
        setMoved(null);
        onError(err instanceof Error ? err.message : String(err));
      });
  }

  /** What a row takes to be dropped on. @param {string | number} key */
  const rowProps = (key) => ({
    onDragOver: (/** @type {import('react').DragEvent} */ event) => {
      // Only rows of this list: files and other drags are left alone.
      if (dragged.current !== null) event.preventDefault();
    },
    onDrop: (/** @type {import('react').DragEvent} */ event) => {
      if (dragged.current === null) return;
      event.preventDefault();
      move(dragged.current, key);
      dragged.current = null;
    },
  });

  /** What the handle of the row `key` takes. @param {string | number} key */
  const handleProps = (key) => ({
    onDragStart: (/** @type {import('react').DragEvent<HTMLElement>} */ event) => {
      dragged.current = key;
      event.dataTransfer?.setData('text/plain', String(key));
      const row = event.currentTarget.closest('tr, li');
      if (row) event.dataTransfer?.setDragImage?.(row, 0, 0);
    },
    onDragEnd: () => {
      dragged.current = null;
    },
    onStep: (/** @type {number} */ step, /** @type {HTMLElement} */ handle) => {
      const keys = ordered.map(keyOf);
      const target = keys[keys.indexOf(key) + step];
      if (target === undefined) return;
      refocus.current = handle;
      move(key, target);
    },
  });

  return { ordered, rowProps, handleProps, announcement };
}
