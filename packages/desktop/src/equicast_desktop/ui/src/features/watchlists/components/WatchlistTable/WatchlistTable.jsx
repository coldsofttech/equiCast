import './WatchlistTable.css';
import config from '../../../../config/config.json';
import { SortHead } from '../../../../shared/components/SortHead/SortHead.jsx';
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
  ['week52', '52-week range', true, false],
  ['since_added_pct', 'Since added', true, true],
  ['note', 'Note', false, false],
];
const SHOWN = COLUMNS.filter(([id]) => config.watchlists.columns.includes(String(id)));
const SHOWN_IDS = SHOWN.map(([id]) => String(id));

/**
 * The symbols of a watchlist with their figures.
 * @param {object} props
 * @param {string} props.name The list's name.
 * @param {import('../../utils/rows.js').Row[]} props.rows
 * @param {{ key: string, ascending: boolean }} props.sort
 * @param {(key: string) => void} props.onSort
 * @param {(symbol: string, note: string) => void} props.onNote
 * @param {(symbol: string) => void} props.onRemove
 */
export function WatchlistTable({ name, rows, sort, onSort, onNote, onRemove }) {
  return (
    <div className="watchlist-table-wrap">
      <table className="watchlist-table">
        <caption className="visually-hidden">{name}</caption>
        <thead>
          <tr>
            {SHOWN.map(([id, label, numeric, sorts]) =>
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
            <th scope="col">
              <span className="visually-hidden">Remove</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <WatchlistRow
              key={row.symbol}
              row={row}
              columns={SHOWN_IDS}
              onNote={(note) => onNote(row.symbol, note)}
              onRemove={() => onRemove(row.symbol)}
            />
          ))}
        </tbody>
      </table>
    </div>
  );
}
