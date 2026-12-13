import '../BuiltInFilters/BuiltInFilters.css';
import { useEffect, useState } from 'react';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { PageLoading } from '../../../../shared/components/PageLoading/PageLoading.jsx';
import { ProBadge } from '../../../../shared/components/ProBadge/ProBadge.jsx';
import { ProNote } from '../../../../shared/components/ProNote/ProNote.jsx';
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
 * @param {import('../../hooks/useBuiltIns.js').BuiltIn} [props.entry] What the API says of the
 *   list. A Pro list is only read once this shows it is not locked.
 * @param {(key: string, count: number) => void} [props.onCount] Told how many rows it has.
 */
export function BuiltInPanel({ builtIn, entry, onCount }) {
  const about = BUILT_INS.get(builtIn);
  const [period, setPeriod] = useState('day');
  const [account, setAccount] = useState('');
  const query = new URLSearchParams();
  if (about?.periods) query.set('period', period);
  if (account) query.set('account_id', account);
  const asked = query.toString();
  const locked = Boolean(entry?.pro_locked);
  const waiting = Boolean(about?.pro) && !entry;
  const source = asked ? `${builtIn}?${asked}` : builtIn;
  const read = useWatchlistRows(about && !waiting && !locked ? source : undefined);
  const { rows, error } = read;
  const loading = waiting || read.loading;
  const limit = entry?.limit;
  const view = useTableView(rows);
  useEffect(() => {
    // One account's holdings are only part of the list.
    if (about && !locked && !loading && !error && !account) onCount?.(builtIn, rows.length);
  }, [about, locked, loading, error, account, rows.length, builtIn, onCount]);
  if (!about) return <p role="alert">There is no such list.</p>;
  const column = rankColumn(about, period);

  return (
    <>
      <div className="watchlists-heading">
        <div>
          <h3>
            {about.name} {about.pro && <ProBadge locked={locked} />}
          </h3>
          <p className="muted">{about.description.replace(' {limit}', limit ? ` ${limit}` : '')}</p>
        </div>
        <div className="watchlists-tools">
          {about.byAccount && <AccountSelect value={account} onChange={setAccount} />}
          {about.periods && <PeriodSwitch value={period} onChange={setPeriod} />}
          {rows.length > 0 && <TableFilter value={view.text} onChange={view.filter} />}
        </div>
      </div>
      {error && <p role="alert">{error}</p>}
      {locked ? (
        <ProNote>your holdings going ex-dividend soon.</ProNote>
      ) : loading ? (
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
