import { useMemo, useState } from 'react';
import config from '../../../config/config.json';
import { arrangeRows } from '../utils/rows.js';

const { pageSize } = config.watchlists;

/**
 * The filter, sort and page of a watchlist's table.
 * @param {import('../utils/rows.js').Row[]} rows
 */
export function useTableView(rows) {
  const [text, setText] = useState('');
  const [sort, setSort] = useState({ key: 'position', ascending: true });
  const [page, setPage] = useState(0);
  const arranged = useMemo(() => arrangeRows(rows, text, sort), [rows, text, sort]);
  const pages = Math.max(1, Math.ceil(arranged.length / pageSize));
  const current = Math.min(page, pages - 1);

  return {
    text,
    sort,
    pages,
    page: current,
    setPage,
    shown: arranged.slice(current * pageSize, (current + 1) * pageSize),
    /** @param {string} value */
    filter: (value) => {
      setText(value);
      setPage(0);
    },
    // The list's own order, with nothing filtered out, is the only one that can be rearranged.
    inOwnOrder: sort.key === 'position' && !text.trim(),
    /** @param {string} key Names sort upwards first, figures downwards; a third click undoes. */
    sortBy: (key) => {
      const first = key === 'symbol';
      setSort((previous) => {
        if (previous.key !== key) return { key, ascending: first };
        if (previous.ascending === first) return { key, ascending: !first };
        return { key: 'position', ascending: true };
      });
      setPage(0);
    },
  };
}
