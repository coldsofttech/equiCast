import { useEffect, useState } from 'react';
import { deleteLogs, getLogLevel, setLogLevel } from '../../../api/logs/index.js';

const LABELS = {
  WARNING: 'Warnings and errors only',
  INFO: 'Also what the app is doing (INFO)',
  DEBUG: 'Everything, for troubleshooting (DEBUG)',
};

/** How much equiCast writes to its log files, and a way to delete them, after a confirmation. */
export function LoggingCard() {
  const [level, setLevel] = useState(null);
  const [levels, setLevels] = useState([]);
  const [confirming, setConfirming] = useState(false);
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getLogLevel()
      .then((body) => {
        setLevel(body.level);
        setLevels(body.levels);
      })
      .catch((err) => setError(err.message));
  }, []);

  async function choose(next) {
    setError('');
    setStatus('');
    try {
      await setLogLevel(next);
      setLevel(next);
      setStatus('Saved');
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove() {
    setError('');
    setStatus('');
    setBusy(true);
    try {
      await deleteLogs();
      setStatus('Logs deleted');
      setConfirming(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="profile-card" aria-labelledby="logging-title">
      <h3 id="logging-title" className="settings-danger-title">
        Logs
      </h3>
      <p className="muted">
        Problems are written to files in the logs folder inside the equiCast folder under Local
        AppData. The level applies at once.
      </p>
      <label>
        Detail
        <span className="login-field">
          <select
            value={level ?? 'WARNING'}
            disabled={level === null}
            onChange={(event) => choose(event.target.value)}
          >
            {levels.map((value) => (
              <option key={value} value={value}>
                {LABELS[value] ?? value}
              </option>
            ))}
          </select>
        </span>
      </label>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="profile-actions">
        {confirming ? (
          <>
            <button type="button" className="settings-delete" disabled={busy} onClick={remove}>
              Yes, delete logs
            </button>
            <button type="button" className="profile-link" onClick={() => setConfirming(false)}>
              Cancel
            </button>
          </>
        ) : (
          <button
            type="button"
            className="settings-delete"
            onClick={() => {
              setStatus('');
              setConfirming(true);
            }}
          >
            Delete logs
          </button>
        )}
        {status && (
          <p className="profile-saved" role="status">
            {status}
          </p>
        )}
      </div>
    </section>
  );
}
