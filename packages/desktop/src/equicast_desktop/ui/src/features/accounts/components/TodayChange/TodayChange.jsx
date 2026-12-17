import { ChangeSkeleton } from '../ChangeSkeleton/ChangeSkeleton.jsx';

/**
 * Today's change in an account's value, with a skeleton until it loads.
 *
 * @param {object} props
 * @param {{ today_change: number | null, today_pct: number | null, updated: Date } | null} props.today
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {(amount: number) => string} props.money
 */
export function TodayChange({ today, hidden, money }) {
  if (!today) return <ChangeSkeleton />;
  const change = today.today_change;
  if (change === null) return null;
  const pct = today.today_pct;
  const up = change >= 0;
  const time = today.updated.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  return (
    <div className="live-price" role="status" aria-label="Today's change">
      <span className="live-price-value">
        {hidden ? '••••••' : `${up ? '+' : '-'}${money(Math.abs(change))}`}
      </span>
      <div className="live-price-meta">
        {pct !== null && (
          <span className={up ? 'live-price-up' : 'live-price-down'}>
            {up ? '▲' : '▼'} {Math.abs(pct).toFixed(2)}%
          </span>
        )}
        <span className="muted" aria-hidden="true">
          |
        </span>
        <span className="muted live-price-time">Today · Updated {time}</span>
      </div>
    </div>
  );
}
