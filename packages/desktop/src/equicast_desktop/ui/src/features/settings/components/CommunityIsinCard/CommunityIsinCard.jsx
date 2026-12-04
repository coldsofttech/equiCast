import { useState } from 'react';
import { refreshCommunityIsins } from '../../../../api/isin/index.js';

/** The community ISIN list, which is refreshed each time the app starts, and a way to do it now. */
export function CommunityIsinCard() {
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function refresh() {
    setError('');
    setStatus('');
    setBusy(true);
    try {
      const { updated } = await refreshCommunityIsins();
      setStatus(updated ? 'Community list updated' : 'Community list is up to date');
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="profile-card" aria-labelledby="community-isins-title">
      <h3 id="community-isins-title" className="settings-danger-title">
        Community ISIN list
      </h3>
      <p className="muted">
        ISINs the community has filled in, used when your market provider has none. It is
        refreshed each time the app starts.
      </p>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="profile-actions">
        <button type="button" className="profile-button" disabled={busy} onClick={refresh}>
          Refresh now
        </button>
        {status && (
          <p className="profile-saved" role="status">
            {status}
          </p>
        )}
      </div>
    </section>
  );
}
