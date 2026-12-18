import './ImportTransactions.css';
import { useEffect, useState } from 'react';
import { listAccounts, listImportRuns } from '../../../../api/accounts/index.js';
import '../../../screener/pages/Screener/Screener.css';
import '../../../screener/components/ScreenerResults/ScreenerTable.css';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import '../../../screener/components/ScreenerResults/ScreenerResults.css';
import { Pager } from '../../../../shared/components/Pager/Pager.jsx';
import { SortHead } from '../../../../shared/components/SortHead/SortHead.jsx';
import { defaultPageSize } from '../../../../utils/pageSize.js';
import { ImportTransactionsSkeleton } from './ImportTransactionsSkeleton.jsx';
import { RunRow } from './RunRow.jsx';

/** The sort key of each column, as the API names it. */
const COLUMNS = /** @type {const} */ ([
  ['created_at', 'Date'],
  ['account_id', 'Account'],
  ['holdings_count', 'Holdings', 'num'],
  ['trades_count', 'Transactions', 'num'],
  ['total_value', 'Total value', 'num'],
]);

/** @typedef {import('./RunRow.jsx').Run} Run */

/**
 * Every confirmed import, a page at a time; a row opens to its holdings and trades.
 *
 * @param {{ user: { id: number, currency?: string }, onImport: () => void }} props
 */
export function ImportTransactions({ user, onImport }) {
  const currency = user.currency ?? 'USD';
  const [runs, setRuns] = useState(/** @type {Run[]} */ ([]));
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(defaultPageSize());
  const [sort, setSort] = useState({ key: 'created_at', ascending: false });
  const [names, setNames] = useState(/** @type {Record<number, string> | null} */ (null));
  const [open, setOpen] = useState(/** @type {number | null} */ (null));
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    listAccounts()
      .then((accounts) => setNames(Object.fromEntries(accounts.map((a) => [a.id, a.name]))))
      .catch(() => setNames({}));
  }, []);

  useEffect(() => {
    let live = true;
    listImportRuns({
      sort: sort.key,
      descending: !sort.ascending,
      limit: pageSize,
      offset: page * pageSize,
    })
      .then((result) => {
        if (!live) return;
        setRuns(result.items);
        setTotal(result.total);
        setError('');
      })
      .catch((err) => live && setError(err.message))
      .finally(() => live && setLoading(false));
    return () => {
      live = false;
    };
  }, [sort, page, pageSize]);

  /** @param {string} key */
  function sortBy(key) {
    setPage(0);
    setOpen(null);
    setSort((now) => ({ key, ascending: now.key === key ? !now.ascending : key === 'account_id' }));
  }

  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (error) return <p role="alert">{error}</p>;
  if (names === null || (loading && runs.length === 0)) return <ImportTransactionsSkeleton />;
  if (!loading && total === 0) {
    return (
      <div className="import-transactions">
        <EmptyState
          title="No imports yet"
          description="Each file you import is listed here, with its holdings and trades."
          action="Import a file"
          onAction={onImport}
        />
      </div>
    );
  }
  return (
    <section className="import-transactions" aria-label="Imports">
      <div className="screener-table-wrap">
        <table className="screener-table import-table" aria-label="Imports">
          <thead>
            <tr>
              {COLUMNS.map(([id, title, align]) => (
                <SortHead key={id} id={id} sort={sort} onSort={sortBy} align={align}>
                  {title}
                </SortHead>
              ))}
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <RunRow
                key={run.id}
                run={run}
                name={names[run.account_id] ?? `Account ${run.account_id}`}
                open={open === run.id}
                onToggle={() => setOpen((now) => (now === run.id ? null : run.id))}
                currency={currency}
                colSpan={COLUMNS.length}
              />
            ))}
          </tbody>
        </table>
      </div>
      <Pager
        page={page}
        pages={pages}
        onPage={(next) => {
          setOpen(null);
          setPage(next);
        }}
        pageSize={pageSize}
        onPageSize={(size) => {
          setOpen(null);
          setPage(0);
          setPageSize(size);
        }}
        label="Import pages"
      />
    </section>
  );
}
