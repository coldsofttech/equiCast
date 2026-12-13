// Joins a list's symbols with their figures, then filters and sorts the rows.

import { mergeRows } from '../../../utils/watchlistRows.js';

export { mergeRows };

/** @typedef {import('../../../utils/watchlistRows.js').Row} Row */

/**
 * The rows whose symbol or name holds `text`, in the order of `sort`. Rows with no value for the
 * sorted column go last either way.
 * @param {Row[]} rows
 * @param {string} text
 * @param {{ key: string, ascending: boolean }} sort
 */
export function arrangeRows(rows, text, sort) {
  const wanted = text.trim().toLowerCase();
  const found = wanted
    ? rows.filter((row) => `${row.symbol} ${row.name ?? ''}`.toLowerCase().includes(wanted))
    : [...rows];
  const direction = sort.ascending ? 1 : -1;
  return found.sort((a, b) => {
    const left = Reflect.get(a, sort.key);
    const right = Reflect.get(b, sort.key);
    if (left == null || right == null) return Number(left == null) - Number(right == null);
    if (typeof left === 'string') return direction * left.localeCompare(String(right));
    return direction * (Number(left) - Number(right));
  });
}
