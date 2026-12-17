import { BsSearch } from 'react-icons/bs';

const STATUS = /** @type {const} */ ([
  ['all', 'All positions'],
  ['held', 'Already held in this account'],
  ['new', 'New to this account'],
]);
const SELECTION = /** @type {const} */ ([
  ['all', 'Ticked and unticked'],
  ['selected', 'Ticked only'],
  ['unselected', 'Unticked only'],
]);

/**
 * The search box and the two filters above the list of positions.
 *
 * @param {{ query: string, onQuery: (query: string) => void, status: string,
 *   onStatus: (status: string) => void, selection: string,
 *   onSelection: (selection: string) => void }} props
 */
export function ReviewFilters({ query, onQuery, status, onStatus, selection, onSelection }) {
  return (
    <div className="screener-toolbar import-toolbar">
      <div className="login-field import-search">
        <BsSearch aria-hidden="true" />
        <input
          type="search"
          aria-label="Search by ticker or name"
          placeholder="Search by ticker or name"
          autoComplete="off"
          value={query}
          onChange={(event) => onQuery(event.target.value)}
        />
      </div>
      <label className="filter-field import-filter">
        <span>Holding</span>
        <span className="login-field">
          <select value={status} onChange={(event) => onStatus(event.target.value)}>
            {STATUS.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </span>
      </label>
      <label className="filter-field import-filter">
        <span>Ticked for import</span>
        <span className="login-field">
          <select value={selection} onChange={(event) => onSelection(event.target.value)}>
            {SELECTION.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </span>
      </label>
    </div>
  );
}
