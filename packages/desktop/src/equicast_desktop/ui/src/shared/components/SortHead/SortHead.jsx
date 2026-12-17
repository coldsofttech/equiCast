import './SortHead.css';
/**
 * A column header that sorts by `id` when clicked.
 * @param {{
 *   id: string,
 *   sort: { key: string, ascending: boolean },
 *   onSort: (key: string) => void,
 *   numeric?: boolean,
 *   align?: string,
 *   className?: string,
 *   children: import('react').ReactNode,
 * }} props
 */
export function SortHead({ id, sort, onSort, numeric = false, align, className, children }) {
  const active = sort.key === id;
  const direction = sort.ascending ? 'ascending' : 'descending';
  return (
    <th
      scope="col"
      className={[numeric && 'num', align, className].filter(Boolean).join(' ') || undefined}
      aria-sort={active ? direction : 'none'}
    >
      <button type="button" className="sort-head-button" onClick={() => onSort(id)}>
        {children}
        <span aria-hidden="true">{active ? (sort.ascending ? '▲' : '▼') : ''}</span>
      </button>
    </th>
  );
}
