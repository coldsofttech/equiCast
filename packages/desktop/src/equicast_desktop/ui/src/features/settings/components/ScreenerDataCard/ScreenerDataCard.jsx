import { useState } from 'react';
import config from '../../../../config/config.json';
import { useScreenerStatus } from '../../../../api/screener/index.js';

const MODES = config.settings.refreshModes;

/** @typedef {'daily' | 'weekly' | 'manual'} RefreshMode */
/** @typedef {{ mode?: RefreshMode, threads?: number }} Draft */

/** When the Screener's data refreshes, whether one is running, and a way to run one now. */
export function ScreenerDataCard() {
  const { status, error, refresh, chooseMode, chooseThreads } = useScreenerStatus();
  // What was picked but not saved yet; a pick that equals what is saved is no change.
  const [draft, setDraft] = useState(/** @type {Draft} */ ({}));
  const [saved, setSaved] = useState(false);
  const running = status?.state === 'running';
  const mode = draft.mode ?? status?.refresh_mode ?? 'daily';
  const threads = draft.threads ?? status?.threads ?? 0;
  const changed = Boolean(status) && (mode !== status.refresh_mode || threads !== status.threads);
  const last = status?.last_completed ? new Date(status.last_completed).toLocaleString() : null;

  /** @param {Draft} change */
  function pick(change) {
    setSaved(false);
    setDraft({ ...draft, ...change });
  }

  /** @param {import('react').FormEvent} event */
  async function save(event) {
    event.preventDefault();
    setSaved(false);
    const results = [];
    if (mode !== status.refresh_mode) results.push(await chooseMode(mode));
    if (threads !== status.threads) results.push(await chooseThreads(threads));
    if (results.every(Boolean)) {
      setDraft({});
      setSaved(true);
    }
  }

  return (
    <section className="profile-card" aria-labelledby="screener-data-title">
      <h3 id="screener-data-title" className="settings-danger-title">
        Screener data
      </h3>
      <p className="muted">
        The Screener works from prices and figures kept on this computer, refreshed in the
        background so searching stays fast.
      </p>
      <form className="settings-main" onSubmit={save}>
        <div className="screener-data-fields">
          <label>
            Refresh
            <span className="login-field">
              <select
                value={mode}
                disabled={!status}
                onChange={(event) =>
                  pick({ mode: /** @type {RefreshMode} */ (event.target.value) })
                }
              >
                {MODES.map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </span>
          </label>
          <label>
            Fetch with
            <span className="login-field">
              <select
                value={threads}
                disabled={!status}
                onChange={(event) => pick({ threads: Number(event.target.value) })}
              >
                {Array.from({ length: (status?.max_threads ?? 0) + 1 }, (_, count) => (
                  <option key={count} value={count}>
                    {count === 0 ? 'One request at a time' : `${count} at once`}
                  </option>
                ))}
              </select>
            </span>
          </label>
        </div>
        <div className="profile-actions">
          <button type="submit" className="login-submit profile-save" disabled={!changed}>
            Save changes
          </button>
          <button
            type="button"
            className="profile-button"
            disabled={!status || running}
            onClick={refresh}
          >
            Refresh now
          </button>
          {saved && (
            <p className="profile-saved" role="status">
              Saved
            </p>
          )}
          <p className="profile-saved" role="status">
            {running
              ? `Refreshing… ${status.done.toLocaleString()} of ${status.total.toLocaleString()}`
              : last
                ? `Last refreshed ${last}`
                : 'Not refreshed yet'}
          </p>
        </div>
      </form>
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
    </section>
  );
}
