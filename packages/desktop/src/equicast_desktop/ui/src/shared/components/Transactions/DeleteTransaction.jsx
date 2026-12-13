import { Spotlight } from '../Spotlight/Spotlight.jsx';

/**
 * Confirm that a trade should be deleted.
 * @param {object} props
 * @param {import('./useTransactions.js').Transaction | null} props.trade The trade, or null to hide.
 * @param {string} [props.symbol] The holding's ticker, for a trade that does not carry its own.
 * @param {string} props.error
 * @param {boolean} props.busy
 * @param {() => void} props.onRemove
 * @param {() => void} props.onClose
 */
export function DeleteTransaction({ trade, symbol, error, busy, onRemove, onClose }) {
  return (
    <Spotlight open={trade !== null} label="Delete transaction" onClose={onClose}>
      <div className="spotlight-confirm">
        <h2>Delete transaction</h2>
        <p>
          This removes the {trade?.side === 'BUY' ? 'buy' : 'sell'} of{' '}
          <strong>
            {trade?.quantity} {trade?.ticker ?? symbol}
          </strong>{' '}
          and works out the holding again. A copy is kept for audit.
        </p>
        {error && (
          <p className="login-error" role="alert">
            {error}
          </p>
        )}
        <div className="profile-actions">
          <button type="button" className="settings-delete" disabled={busy} onClick={onRemove}>
            Delete transaction
          </button>
          <button type="button" className="button-outline" data-autofocus onClick={onClose}>
            Cancel
          </button>
        </div>
      </div>
    </Spotlight>
  );
}
