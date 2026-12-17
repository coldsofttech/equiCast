import { useMarketSyncStatus } from '../../../../api/market-sync/index.js';
import config from '../../../../config/config.js';
import { Select } from '../Select/Select.jsx';
import './MarketDataCard.css';

/**
 * Describes the sync's state for the status line.
 * @param {{ state: string, done: number, total: number, rate_limited: boolean,
 *   error: string, last_completed: string | null }} status
 * @returns {{ tone: 'running' | 'failed' | 'ok' | 'idle', text: string }}
 */
function describe(status) {
  if (status.state === 'running') {
    const limited = status.rate_limited ? ' (waiting, the vendor is limiting requests)' : '';
    return { tone: 'running', text: `Updating: ${status.done} of ${status.total}${limited}` };
  }
  if (status.state === 'failed') {
    return {
      tone: 'failed',
      text: `The last update failed${status.error ? `: ${status.error}` : ''}`,
    };
  }
  if (!status.last_completed) return { tone: 'idle', text: 'Not updated yet' };
  return {
    tone: 'ok',
    text: `Up to date as of ${new Date(status.last_completed).toLocaleString()}`,
  };
}

/** Shows how the shared market data is kept up to date, and lets it be refreshed now. */
export function MarketDataCard() {
  const { status, error, refresh, chooseThreads, chooseRefreshMinutes } = useMarketSyncStatus();
  const running = status?.state === 'running';
  const summary = status && describe(status);
  return (
    <section className="profile-card" aria-labelledby="market-data-title">
      <h3 id="market-data-title">Market data</h3>
      <p className="muted">
        Prices, history and company details of everything held or watched on this computer are kept
        up to date in the background, so screens open without waiting for the data vendor.
      </p>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {summary && (
        <p className="market-data__status" role="status">
          <span
            className={`market-data__dot market-data__dot--${summary.tone}`}
            aria-hidden="true"
          />
          {summary.text}
        </p>
      )}
      {status && (
        <div className="profile-row">
          <Select
            label="Requests at once"
            value={String(status.threads)}
            options={Array.from({ length: status.max_threads + 1 }, (_, count) => [
              String(count),
              count === 0 ? 'One after another' : String(count),
            ])}
            onChange={(event) => chooseThreads(Number(event.target.value))}
          />
          <Select
            label="Live price refresh (minutes)"
            value={String(status.refresh_minutes)}
            options={[...new Set([...config.marketSync.refreshChoices, status.refresh_minutes])]
              .sort((a, b) => a - b)
              .map((minutes) => [String(minutes), String(minutes)])}
            onChange={(event) => chooseRefreshMinutes(Number(event.target.value))}
          />
        </div>
      )}
      <div className="profile-actions">
        <button type="button" className="profile-button market-data__button" onClick={refresh}>
          {running ? 'Restart update' : 'Update now'}
        </button>
      </div>
    </section>
  );
}
