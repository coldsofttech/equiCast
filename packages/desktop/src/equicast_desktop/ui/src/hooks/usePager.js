import { useMemo, useState } from 'react';

/**
 * Split a list into pages. The page goes back to the first when `resetKey` changes, such as when a
 * filter or sort changes, and never points past the last page when the list gets shorter.
 *
 * @template T
 * @param {T[]} items
 * @param {number} pageSize
 * @param {string} [resetKey]
 * @returns {{ page: number, pages: number, shown: T[], setPage: (page: number) => void }}
 */
export function usePager(items, pageSize, resetKey = '') {
  const [page, setPage] = useState(0);
  const [seen, setSeen] = useState(resetKey);
  if (seen !== resetKey) {
    setSeen(resetKey);
    setPage(0);
  }
  const pages = Math.max(1, Math.ceil(items.length / pageSize));
  const current = Math.min(page, pages - 1);
  const shown = useMemo(
    () => items.slice(current * pageSize, (current + 1) * pageSize),
    [items, current, pageSize],
  );
  return { page: current, pages, shown, setPage };
}
