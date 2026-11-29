import { useScreenerStatus } from '../../api/hooks/useScreenerStatus.js';

const MODES = [
  ['daily', 'Daily, when the app first starts each day'],
  ['weekly', 'Weekly'],
  ['manual', 'Only when I ask'],
];

/** When the Screener's data refreshes, whether one is running, and a way to run one now. */
export function ScreenerDataCard() {
  const { status, error, refresh, chooseMode } = useScreenerStatus();
  const running = status?.state === 'running';
  const last = status?.last_completed ? new Date(status.last_completed).toLocaleString() : null;

  return (
    <section className="profile-card" aria-labelledby="screener-data-title">
      <h3 id="screener-data-title" className="settings-danger-title">
        Screener data
      </h3>
      <p className="muted">
        The Screener works from prices and figures kept on this computer, refreshed in the
        background so searching stays fast.
      </p>
      <label className="login-field">
        <span>Refresh</span>
        <select
          value={status?.refresh_mode ?? 'daily'}
          disabled={!status}
          onChange={(event) => chooseMode(event.target.value)}
        >
          {MODES.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {status?.state === 'failed' && status.error && (
        <p className="login-error" role="alert">
          The last refresh stopped: {status.error}
        </p>
      )}
      <div className="profile-actions">
        <button type="button" className="profile-button" disabled={!status || running} onClick={refresh}>
          Refresh now
        </button>
        <p className="profile-saved" role="status">
          {running
            ? `Refreshing… ${status.done.toLocaleString()} of ${status.total.toLocaleString()}`
            : last
              ? `Last refreshed ${last}`
              : 'Not refreshed yet'}
        </p>
      </div>
    </section>
  );
}
