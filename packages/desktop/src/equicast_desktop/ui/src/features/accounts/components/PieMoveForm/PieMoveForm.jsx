import { useState } from 'react';
import { FULL, toHundredths } from '../../utils/allocation.js';

/**
 * The form shown in the Import and Export drawer. It is mounted only while the drawer is open.
 *
 * @param {object} props
 * @param {'import' | 'export'} props.mode Import moves from the account into the pie; export, the
 *   other way.
 * @param {{ symbol: string, quantity: number }[]} props.options What can be moved: holdings of the
 *   source that have a quantity.
 * @param {(move: {symbol: string, percent: number}) => Promise<void>} props.onSubmit
 */
export function PieMoveForm({ mode, options, onSubmit }) {
  const importing = mode === 'import';
  const [symbol, setSymbol] = useState(options[0]?.symbol ?? '');
  const [percent, setPercent] = useState('100');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const chosen = options.find((item) => item.symbol === symbol);
  const amount = Number(percent);
  const hundredths = toHundredths(percent);
  const validPercent = hundredths !== null && hundredths > 0 && hundredths <= FULL;

  /** @param {import('react').FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      await onSubmit({ symbol, percent: amount });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  }

  if (options.length === 0) {
    return (
      <p className="muted">
        {importing
          ? 'This account has no holding with a quantity to move into the pie.'
          : 'This pie has no holding with a quantity to move into the account.'}
      </p>
    );
  }
  return (
    <form className="drawer-form" onSubmit={submit}>
      <p className="muted">
        {importing
          ? 'The quantity moves out of the account into the pie; targets do not change.'
          : 'The quantity moves out of the pie into the account; its target stays.'}
      </p>
      <label>
        Holding
        <span className="login-field">
          <select value={symbol} onChange={(event) => setSymbol(event.target.value)}>
            {options.map((item) => (
              <option key={item.symbol} value={item.symbol}>
                {item.symbol} ({item.quantity} held)
              </option>
            ))}
          </select>
        </span>
      </label>
      <label>
        Percentage of the quantity held
        <span className="login-field">
          <input
            type="text"
            inputMode="decimal"
            value={percent}
            aria-invalid={!validPercent}
            onChange={(event) => setPercent(event.target.value)}
          />
        </span>
      </label>
      {chosen && validPercent && (
        <p className="muted">
          Moves about {Math.round(chosen.quantity * amount * 1e6) / 1e8} of {chosen.quantity}.
        </p>
      )}
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="profile-actions">
        <button
          type="submit"
          className="login-submit profile-save"
          disabled={busy || !validPercent}
        >
          {importing ? 'Import into pie' : 'Export to account'}
        </button>
      </div>
    </form>
  );
}
