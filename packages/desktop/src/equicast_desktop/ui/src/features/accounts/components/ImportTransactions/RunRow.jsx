import { Link } from 'react-router-dom';
import { formatPrice } from '../../../../utils/format.js';
import { RunDetail } from './RunDetail.jsx';

/**
 * @typedef {{ id: number, account_id: number, source: string, created_at: string,
 *   holdings_count: number, trades_count: number, total_value: number }} Run
 */

/**
 * A run's row, and below it, when open, its details.
 *
 * @param {{ run: Run, name: string, open: boolean, onToggle: () => void,
 *   currency: string, colSpan: number }} props
 */
export function RunRow({ run, name, open, onToggle, currency, colSpan }) {
  return (
    <>
      <tr>
        <td>
          <button
            type="button"
            className="import-transactions-toggle"
            aria-expanded={open}
            onClick={onToggle}
          >
            <span aria-hidden="true">{open ? '▾' : '▸'}</span>{' '}
            {new Date(run.created_at).toLocaleString()}
          </button>
        </td>
        <td>
          <Link to={`/accounts/${run.account_id}`}>{name}</Link>
        </td>
        <td className="num">{run.holdings_count}</td>
        <td className="num">{run.trades_count}</td>
        <td className="num">{formatPrice(run.total_value, currency)}</td>
      </tr>
      {open && (
        <tr>
          <td colSpan={colSpan}>
            <RunDetail runId={run.id} currency={currency} />
          </td>
        </tr>
      )}
    </>
  );
}
