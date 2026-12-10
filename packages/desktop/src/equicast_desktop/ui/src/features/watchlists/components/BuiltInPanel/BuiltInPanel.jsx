import '../BuiltInFilters/BuiltInFilters.css';
import { useEffect, useState } from 'react';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { PageLoading } from '../../../../shared/components/PageLoading/PageLoading.jsx';
import { useTableView } from '../../hooks/useTableView.js';
import { useWatchlistRows } from '../../../../hooks/useWatchlistRows.js';
import { BUILT_INS, rankColumn } from '../../utils/builtIns.js';
import { AccountSelect } from '../BuiltInFilters/AccountSelect.jsx';
import { PeriodSwitch } from '../BuiltInFilters/PeriodSwitch.jsx';
import { TableFilter } from '../TableControls/TableFilter.jsx';
import { TablePager } from '../TableControls/TablePager.jsx';
import { WatchlistTable } from '../WatchlistTable/WatchlistTable.jsx';

/**
 * A built-in list: the same table as the user's lists, with nothing to change in it.
 * @param {object} props
 * @param {string} props.builtIn Which list, such as "holdings".
 * @param {number | null} [props.limit] The most rows it holds, where capped.
 * @param {(key: string, count: number) => void} [props.onCount] Told how many rows it has.
 */
export function BuiltInPanel({ builtIn, limit, onCount }) {
  const about = BUILT_INS.get(builtIn);
  const [period, setPeriod] = useState('day');
  const [account, setAccount] = useState('');
  const query = new URLSearchParams();
  if (about?.periods) query.set('period', period);
  if (account) query.set('account_id', account);
  const asked = query.toString();
  const { rows, error, loading } = useWatchlistRows(
    about && (asked ? `${builtIn}?${asked}` : builtIn),
  );
  const view = useTableView(rows);
  useEffect(() => {
    // One account's holdings are only part of the list.
    if (about && !loading && !error && !account) onCount?.(builtIn, rows.length);
  }, [about, loading, error, account, rows.length, builtIn, onCount]);
  if (!about) return <p role="alert">There is no such list.</p>;
  const column = rankColumn(about, period);

  return (
    <>
      <div className="watchlists-heading">
        <div>
          <h3>{about.name}</h3>
          <p className="muted">{about.description.replace(' {limit}', limit ? ` ${limit}` : '')}</p>
        </div>
        <div className="watchlists-tools">
          {about.byAccount && <AccountSelect value={account} onChange={setAccount} />}
          {about.periods && <PeriodSwitch value={period} onChange={setPeriod} />}
          {rows.length > 0 && <TableFilter value={view.text} onChange={view.filter} />}
        </div>
      </div>
      {error && <p role="alert">{error}</p>}
      {loading ? (
        <PageLoading label={`Loading ${about.name}…`} />
      ) : rows.length === 0 ? (
        !error && <EmptyState title="Nothing here" description={about.empty} />
      ) : (
        <>
          <WatchlistTable
            name={about.name}
            rows={view.shown}
            extra={column ? [column] : []}
            sort={view.sort}
            onSort={view.sortBy}
          />
          <TablePager page={view.page} pages={view.pages} onPage={view.setPage} />
        </>
      )}
    </>
  );
}
