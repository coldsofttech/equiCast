import { useState } from 'react';
import { resetCache } from '../../../../api/settings/index.js';

/** Deletes the market and Screener data stored on this computer, after a confirmation. */
export function ResetCacheCard() {
  const [confirming, setConfirming] = useState(false);
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function clear() {
    setError('');
    setStatus('');
    setBusy(true);
    try {
      await resetCache();
      setStatus('Cache reset');
      setConfirming(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="profile-card settings-danger" aria-labelledby="reset-cache-title">
      <h3 id="reset-cache-title" className="settings-danger-title">
        Reset cache
      </h3>
      <p className="muted">
        Deletes the market data and the Screener data stored on this computer. They are downloaded
        again when needed.
      </p>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="profile-actions">
        {confirming ? (
          <>
            <button type="button" className="settings-delete" disabled={busy} onClick={clear}>
              Yes, reset cache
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
            Reset cache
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
