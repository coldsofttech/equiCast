/**
 * @typedef {{ sort: string, order: 'asc' | 'desc' }} Sorting
 */

/** The columns of the accounts table: the API's sort name, the heading and whether it is a figure. */
export const accountColumns = [
  { sort: 'name', label: 'Name', numeric: false },
  { sort: 'type', label: 'Type', numeric: false },
  { sort: 'vendor', label: 'Provider', numeric: false },
  { sort: 'value', label: 'Total value', numeric: true },
  { sort: 'profit', label: 'Profit / loss', numeric: true },
  { sort: 'profit_pct', label: 'Profit / loss %', numeric: true },
  { sort: 'pies', label: 'Pies', numeric: true },
  { sort: 'holdings', label: 'Holdings', numeric: true },
];

/** @type {Sorting} */
export const defaultSorting = { sort: 'value', order: 'desc' };

/**
 * What the table is sorted by after a heading is clicked: the other order for the column it is
 * already sorted by, otherwise that column, with the biggest figures or the first letters first.
 *
 * @param {Sorting} current
 * @param {string} column
 * @returns {Sorting}
 */
export function nextSorting(current, column) {
  if (current.sort === column) {
    return { sort: column, order: current.order === 'asc' ? 'desc' : 'asc' };
  }
  const numeric = accountColumns.find((c) => c.sort === column)?.numeric;
  return { sort: column, order: numeric ? 'desc' : 'asc' };
}
