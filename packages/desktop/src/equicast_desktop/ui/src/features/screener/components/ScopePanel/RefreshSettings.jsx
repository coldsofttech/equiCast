import { useState } from 'react';
import { BsArrowClockwise, BsCheck2, BsTrash } from 'react-icons/bs';
import config from '../../../../config/config.json';
import { useScreenerStatus } from '../../../../api/screener/index.js';

const MODES = config.settings.refreshModes;

/** @typedef {'daily' | 'weekly' | 'manual'} RefreshMode */
/** @typedef {{ mode?: RefreshMode, threads?: number }} Draft */

/**
 * When this user's Screener data refreshes, how many requests run at once, and a way to refresh now.
 * @param {{ onStarted?: () => void }} props Called after a refresh or reset begins, so the page can follow it.
 */
export function RefreshSettings({ onStarted = () => {} }) {
  const { status, error, refresh, reset, chooseMode, chooseThreads } = useScreenerStatus();
  // What was picked but not saved yet; a pick that equals what is saved is no change.
  const [draft, setDraft] = useState(/** @type {Draft} */ ({}));
  const [saved, setSaved] = useState(false);
  // The first click on Reset cache only asks; the second, on the same button, does it.
  const [confirming, setConfirming] = useState(false);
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

  async function resetCache() {
    if (!confirming) {
      setConfirming(true);
      return;
    }
    setConfirming(false);
    await reset();
    onStarted();
  }

  return (
    <div className="scope-refresh">
      <p className="muted">
        How your Screener data is kept up to date in the background. These choices are yours alone.
      </p>
      <form className="scope-refresh-form" onSubmit={save}>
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
          <button
            type="submit"
            className="button-primary scope-action"
            disabled={!changed}
            aria-label="Apply refresh settings"
            title="Apply refresh settings"
          >
            <BsCheck2 className="scope-action-icon" aria-hidden="true" />
            <span className="scope-action-text">Apply refresh settings</span>
          </button>
          <button
            type="button"
            className="button-outline scope-action"
            aria-label="Refresh now"
            title="Refresh now"
            disabled={!status || running}
            onClick={async () => {
              await refresh();
              onStarted();
            }}
          >
            <BsArrowClockwise className="scope-action-icon" aria-hidden="true" />
            <span className="scope-action-text">Refresh now</span>
          </button>
          <button
            type="button"
            className={`settings-delete scope-action${confirming ? ' scope-action-confirming' : ''}`}
            aria-label={confirming ? 'Click again to confirm' : 'Reset cache'}
            title={confirming ? 'Click again to confirm' : 'Reset cache'}
            disabled={!status}
            onClick={resetCache}
            onBlur={() => setConfirming(false)}
          >
            <BsTrash className="scope-action-icon" aria-hidden="true" />
            <span className="scope-action-text">
              {confirming ? 'Click again to confirm' : 'Reset cache'}
            </span>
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
    </div>
  );
}
