import '../../../../styles/watchlistTable.css';
import './PinnedRows.css';
import { useEffect } from 'react';
import { BsInbox } from 'react-icons/bs';
import { Link } from 'react-router-dom';
import config from '../../../../config/config.js';
import { Sparkline } from '../../../../charts/price/Sparkline.jsx';
import { useRefreshTick } from '../../../../hooks/useRefreshTick.js';
import { useWatchlistRows } from '../../../../hooks/useWatchlistRows.js';
import { InstrumentIcon } from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';
import { PinnedWatchlistRowsSkeleton } from '../PinnedWatchlistSkeleton/PinnedWatchlistSkeleton.jsx';
import { PercentCell } from '../../../../shared/components/PercentCell/PercentCell.jsx';
import { formatFigure } from '../../../../utils/figures.js';

const { dashboardRows } = config.watchlists;
const { routes } = config.dock;

/**
 * The first rows of one watchlist, in its own order, read again at the live refresh interval.
 *
 * @param {object} props
 * @param {import('../../../../hooks/useWatchlists.js').Watchlist} props.list
 * @param {number} [props.refreshMinutes]
 */
export function PinnedRows({ list, refreshMinutes = 5 }) {
  const { rows, error, loading, reload } = useWatchlistRows(list.id);
  const tick = useRefreshTick(refreshMinutes, false);

  useEffect(() => {
    if (tick) reload();
  }, [tick, reload]);

  if (loading) return <PinnedWatchlistRowsSkeleton label={`Loading ${list.name}…`} />;
  return (
    <>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {rows.length === 0 ? (
        !error && (
          <div className="pinned-empty">
            <BsInbox className="pinned-empty-icon" aria-hidden="true" />
            <p className="muted">Nothing in {list.name} yet.</p>
            <Link
              className="button-primary"
              to={`${config.dock.routes.watchlists}/${list.id}`}
              state={{ add: true }}
            >
              Add your first holding
            </Link>
          </div>
        )
      ) : (
        <div className="watchlist-table-wrap">
          <table className="watchlist-table">
            <caption className="visually-hidden">{list.name}</caption>
            <thead>
              <tr>
                <th scope="col">Instrument</th>
                <th scope="col" className="num">
                  Price
                </th>
                <th scope="col" className="num">
                  Day
                </th>
                <th scope="col">Trend</th>
              </tr>
            </thead>
            <tbody>
              {rows.slice(0, dashboardRows).map((row) => (
                <tr key={row.symbol}>
                  <td>
                    <Link
                      className="watchlist-link"
                      to={`${routes.holdings}/${encodeURIComponent(row.symbol)}`}
                    >
                      <InstrumentIcon
                        url={row.icon_url ?? undefined}
                        symbol={row.symbol}
                        type={row.instrument_type}
                      />
                      <strong>{row.symbol}</strong>
                      <span className="muted">{row.name}</span>
                    </Link>
                  </td>
                  <td className="num">
                    {formatFigure(row.price, row.currency)}
                    {row.base_currency && (
                      <small className="muted">
                        {formatFigure(row.base_price, row.base_currency)}
                      </small>
                    )}
                  </td>
                  <PercentCell value={row.change_day_pct} />
                  <td>
                    <Sparkline
                      values={row.trend}
                      label={`${row.symbol} price over the last year`}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
