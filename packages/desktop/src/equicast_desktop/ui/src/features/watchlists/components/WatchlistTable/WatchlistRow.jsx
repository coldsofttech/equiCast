import { Fragment } from 'react';
import { BsTrash } from 'react-icons/bs';
import { Link } from 'react-router-dom';
import config from '../../../../config/config.json';
import { Sparkline } from '../../../../charts/price/Sparkline.jsx';
import {
  InstrumentIcon,
  TypeBadge,
} from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';
import { formatMoneyCompact } from '../../../../utils/format.js';
import { formatFigure } from '../../../../utils/figures.js';
import { NoteCell } from '../NoteCell/NoteCell.jsx';
import { PercentCell } from '../../../../shared/components/PercentCell/PercentCell.jsx';

const { routes } = config.dock;
const PERCENT_DECIMALS = config.format.percentDecimals;

/**
 * One symbol of a watchlist.
 * @param {object} props
 * @param {import('../../utils/rows.js').Row} props.row
 * @param {string[]} props.columns The columns to show, in order.
 * @param {(note: string) => void} props.onNote
 * @param {() => void} [props.onRemove] Left out where the list cannot be changed.
 * @param {import('react').ReactNode} [props.handle] The grip the row is moved by.
 * @param {object} [props.rowProps] What lets another row be dropped on this one.
 */
export function WatchlistRow({ row, columns, onNote, onRemove, handle, rowProps }) {
  const range =
    row.week52_low == null || row.week52_high == null
      ? '—'
      : `${formatFigure(row.week52_low, row.currency)} – ${formatFigure(row.week52_high, row.currency)}`;
  const cells = new Map([
    [
      'symbol',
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
      </td>,
    ],
    [
      'instrument_type',
      <td>
        <TypeBadge type={row.instrument_type} />
      </td>,
    ],
    [
      'price',
      <td className="num">
        {formatFigure(row.price, row.currency)}
        {row.base_currency && (
          <small className="muted">{formatFigure(row.base_price, row.base_currency)}</small>
        )}
      </td>,
    ],
    ['change_day_pct', <PercentCell value={row.change_day_pct} />],
    ['change_1w_pct', <PercentCell value={row.change_1w_pct} />],
    ['change_1m_pct', <PercentCell value={row.change_1m_pct} />],
    ['change_1y_pct', <PercentCell value={row.change_1y_pct} />],
    [
      'trend',
      <td>
        <Sparkline values={row.trend} label={`${row.symbol} price over the last year`} />
      </td>,
    ],
    [
      'market_cap',
      <td className="num">
        {row.market_cap == null || !row.currency
          ? '—'
          : formatMoneyCompact(row.market_cap, row.currency)}
      </td>,
    ],
    ['pe_ratio', <td className="num">{row.pe_ratio == null ? '—' : row.pe_ratio.toFixed(2)}</td>],
    [
      'dividend_yield',
      <td className="num">
        {row.dividend_yield == null ? '—' : `${row.dividend_yield.toFixed(PERCENT_DECIMALS)}%`}
      </td>,
    ],
    ['week52', <td className="num">{range}</td>],
    ['ex_dividend_date', <td className="num">{row.ex_dividend_date || '—'}</td>],
    ['since_added_pct', <PercentCell value={row.since_added_pct} />],
    [
      'note',
      <td>
        <NoteCell key={row.note} symbol={row.symbol} note={row.note} onSave={onNote} />
      </td>,
    ],
  ]);
  return (
    <tr {...rowProps}>
      {onRemove && <td className="watchlist-handle">{handle}</td>}
      {columns.map((id) => (
        <Fragment key={id}>{cells.get(id)}</Fragment>
      ))}
      {onRemove && (
        <td>
          <button
            type="button"
            className="icon-button"
            aria-label={`Remove ${row.symbol}`}
            title="Remove"
            onClick={onRemove}
          >
            <BsTrash aria-hidden="true" />
          </button>
        </td>
      )}
    </tr>
  );
}
