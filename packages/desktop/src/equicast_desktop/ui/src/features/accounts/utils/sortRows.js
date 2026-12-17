/**
 * Sort rows by a key, ascending or descending.
 *
 * @template T
 * @param {T[]} rows
 * @param {(row: T) => string | number} key
 * @param {boolean} ascending
 */
export function sortRows(rows, key, ascending) {
  return [...rows].sort((a, b) => {
    const x = key(a);
    const y = key(b);
    const order =
      typeof x === 'number' && typeof y === 'number' ? x - y : `${x}`.localeCompare(`${y}`);
    return ascending ? order : -order;
  });
}
