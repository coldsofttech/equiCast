import './ScreenerResults.css';
import { BsBoxArrowUpRight } from 'react-icons/bs';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { PAGE_SIZE } from '../../helpers/screenerFilters.js';
import { ScreenerTable } from './ScreenerTable.jsx';

/**
 * The chips of the filters in use, what matched, a way to ask for a missing ticker, and the pages.
 * @param {{
 *   chips: {field: string, label: string}[],
 *   rows: object[],
 *   total: number,
 *   error?: string | null,
 *   busy?: boolean,
 *   requestUrl?: string | null,
 *   downloading?: boolean,
 *   sort: {key: string, ascending: boolean},
 *   info: {valuation?: boolean, cap?: string},
 *   page: number,
 *   onChange: (field: string, value: string) => void,
 *   onReset: () => void,
 *   onSort: (key: string) => void,
 *   onPage: (page: number) => void,
 * }} props
 */
export function ScreenerResults({
  chips,
  rows,
  total,
  error,
  busy,
  requestUrl,
  downloading,
  sort,
  info,
  page,
  onChange,
  onReset,
  onSort,
  onPage,
}) {
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const empty = !error && !busy && rows.length === 0;

  return (
    <div className="screener-results">
      {chips.length > 0 && (
        <ul className="screener-chips" aria-label="Active filters">
          {chips.map((chip) => (
            <li key={chip.field}>
              <button
                type="button"
                className="screener-chip"
                aria-label={`Remove filter ${chip.label}`}
                onClick={() => onChange(chip.field, '')}
              >
                {chip.label} <span aria-hidden="true">✕</span>
              </button>
            </li>
          ))}
          <li>
            <button type="button" className="screener-clear" onClick={onReset}>
              Clear all
            </button>
          </li>
        </ul>
      )}

      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}

      {empty && (
        <EmptyState
          title="No matches"
          description={
            downloading
              ? 'The data is still being downloaded. Results appear as it arrives.'
              : 'Try loosening a filter, or start again from a preset.'
          }
          action="Reset filters"
          onAction={onReset}
        />
      )}
      {empty && requestUrl && (
        <p className="muted screener-request">
          Can&apos;t find it?{' '}
          <a
            className="profile-link isin-panel-link"
            href={requestUrl}
            target="_blank"
            rel="noopener noreferrer"
          >
            Request this ticker on GitHub
            <BsBoxArrowUpRight aria-hidden="true" />
          </a>
        </p>
      )}

      {rows.length > 0 && (
        <ScreenerTable rows={rows} busy={busy} sort={sort} info={info} onSort={onSort} />
      )}

      {total > PAGE_SIZE && (
        <nav className="screener-pager" aria-label="Pages">
          <button type="button" disabled={page === 0} onClick={() => onPage(page - 1)}>
            Previous
          </button>
          <span className="muted">
            Page {page + 1} of {pages}
          </span>
          <button type="button" disabled={page + 1 >= pages} onClick={() => onPage(page + 1)}>
            Next
          </button>
        </nav>
      )}
    </div>
  );
}
