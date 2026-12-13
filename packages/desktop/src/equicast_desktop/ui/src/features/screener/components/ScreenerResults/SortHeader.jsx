/**
 * A column header that sorts by `id` when clicked.
 * @param {{
 *   id: string,
 *   sort: {key: string, ascending: boolean},
 *   onSort: (key: string) => void,
 *   children: import('react').ReactNode,
 *   align?: string,
 *   className?: string,
 * }} props
 */
export function SortHeader({ id, sort, onSort, children, align, className }) {
  const active = sort.key === id;
  const direction = sort.ascending ? 'ascending' : 'descending';
  return (
    <th
      scope="col"
      aria-sort={active ? direction : 'none'}
      className={[align, className].filter(Boolean).join(' ')}
    >
      <button type="button" className="screener-sort" onClick={() => onSort(id)}>
        {children}
        <span aria-hidden="true">{active ? (sort.ascending ? '▲' : '▼') : ''}</span>
      </button>
    </th>
  );
}
