import '../../../../styles/watchlistTable.css';
import './WatchlistTable.css';
import config from '../../../../config/config.json';
import { SortHead } from '../../../../shared/components/SortHead/SortHead.jsx';
import { DragHandle } from '../../../../shared/components/DragHandle/DragHandle.jsx';
import { WatchlistRow } from './WatchlistRow.jsx';

// Every column in order: its name, the heading, whether it holds numbers and whether it sorts.
const COLUMNS = [
  ['symbol', 'Instrument', false, true],
  ['instrument_type', 'Type', false, true],
  ['price', 'Price', true, true],
  ['change_day_pct', 'Day', true, true],
  ['change_1w_pct', '1W', true, true],
  ['change_1m_pct', '1M', true, true],
  ['change_1y_pct', '1Y', true, true],
  ['trend', 'Trend', false, false],
  ['market_cap', 'Market cap', true, true],
  ['pe_ratio', 'P/E', true, true],
  ['dividend_yield', 'Yield', true, true],
  ['ex_dividend_date', 'Ex-dividend', true, true],
  ['week52', '52-week range', true, false],
  ['since_added_pct', 'Since added', true, true],
  ['note', 'Note', false, false],
];
/**
 * The symbols of a watchlist with their figures.
 * @param {object} props
 * @param {string} props.name The list's name.
 * @param {import('../../utils/rows.js').Row[]} props.rows
 * @param {{ key: string, ascending: boolean }} props.sort
 * @param {string[]} [props.extra] Columns to show besides the usual ones.
 * @param {(key: string) => void} props.onSort
 * @param {ReturnType<typeof import('../../../../hooks/useDragOrder.js').useDragOrder> | null} [props.order]
 *   How rows are rearranged, or null while they cannot be.
 * @param {(symbol: string, note: string) => void} [props.onNote]
 * @param {(symbol: string) => void} [props.onRemove] Left out where the list cannot be changed.
 */
export function WatchlistTable({ name, rows, sort, extra = [], order, onSort, onNote, onRemove }) {
  const wanted = new Set([...config.watchlists.columns, ...extra]);
  const shown = COLUMNS.filter(([id]) => wanted.has(String(id)));
  const ids = shown.map(([id]) => String(id));
  // Without a way to remove, the list is built in: no grips, no remove buttons.
  const editable = Boolean(onRemove);
  return (
    <div className="watchlist-table-wrap">
      <table className={`watchlist-table${editable ? ' watchlist-table-editable' : ''}`}>
        <caption className="visually-hidden">{name}</caption>
        <thead>
          <tr>
            {editable && (
              <th scope="col">
                <span className="visually-hidden">Order</span>
              </th>
            )}
            {shown.map(([id, label, numeric, sorts]) =>
              sorts ? (
                <SortHead
                  key={String(id)}
                  id={String(id)}
                  sort={sort}
                  onSort={onSort}
                  numeric={Boolean(numeric)}
                >
                  {label}
                </SortHead>
              ) : (
                <th key={String(id)} scope="col" className={numeric ? 'num' : undefined}>
                  {label}
                </th>
              ),
            )}
            {editable && (
              <th scope="col">
                <span className="visually-hidden">Remove</span>
              </th>
            )}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <WatchlistRow
              key={row.symbol}
              row={row}
              columns={ids}
              rowProps={order?.rowProps(row.symbol)}
              handle={order && <DragHandle name={row.symbol} {...order.handleProps(row.symbol)} />}
              onNote={(note) => onNote?.(row.symbol, note)}
              onRemove={onRemove && (() => onRemove(row.symbol))}
            />
          ))}
        </tbody>
      </table>
    </div>
  );
}
