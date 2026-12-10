import { useState } from 'react';
import { removeWatchlistItems, setWatchlistNote } from '../../../../api/watchlists/index.js';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { useTableView } from '../../hooks/useTableView.js';
import { useWatchlistRows } from '../../hooks/useWatchlistRows.js';
import { WatchlistTable } from './WatchlistTable.jsx';

/**
 * The open watchlist: its heading with the filter and actions, then the table and pages.
 * @param {object} props
 * @param {import('../../hooks/useWatchlists.js').Watchlist} props.list
 * @param {import('react').ReactNode} props.heading The list's name and description.
 * @param {import('react').ReactNode} props.actions What can be done with the list.
 * @param {() => void} props.onChanged Called when symbols were removed.
 */
export function WatchlistPanel({ list, heading, actions, onChanged }) {
  const { rows, error, loading, reload } = useWatchlistRows(list.id);
  const view = useTableView(rows);
  const [failure, setFailure] = useState('');

  /** @param {Promise<unknown>} change @param {() => void} then */
  const apply = (change, then) =>
    change
      .then(() => {
        setFailure('');
        then();
      })
      .catch((err) => setFailure(err instanceof Error ? err.message : String(err)));

  const header = (
    <div className="watchlists-heading">
      {heading}
      <div className="watchlists-tools">
        {rows.length > 0 && (
          <div className="search">
            <input
              type="search"
              aria-label="Filter this watchlist"
              placeholder="Filter by symbol or name"
              value={view.text}
              onChange={(event) => view.filter(event.target.value)}
            />
          </div>
        )}
        {actions}
      </div>
    </div>
  );
  if (loading) {
    return (
      <>
        {header}
        <p className="muted">Loading…</p>
      </>
    );
  }
  return (
    <>
      {header}
      {(error || failure) && <p role="alert">{error || failure}</p>}
      {rows.length === 0 ? (
        !error && (
          <EmptyState title="Nothing here yet" description="Add instruments to follow them." />
        )
      ) : (
        <>
          <WatchlistTable
            name={list.name}
            rows={view.shown}
            sort={view.sort}
            onSort={view.sortBy}
            onNote={(symbol, note) => apply(setWatchlistNote(list.id, symbol, note), reload)}
            onRemove={(symbol) =>
              apply(removeWatchlistItems(list.id, [symbol]), () => {
                reload();
                onChanged();
              })
            }
          />
          {view.pages > 1 && (
            <div className="watchlist-pages">
              <button
                type="button"
                className="button-outline"
                disabled={view.page === 0}
                onClick={() => view.setPage(view.page - 1)}
              >
                Previous
              </button>
              <span>
                Page {view.page + 1} of {view.pages}
              </span>
              <button
                type="button"
                className="button-outline"
                disabled={view.page === view.pages - 1}
                onClick={() => view.setPage(view.page + 1)}
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </>
  );
}
