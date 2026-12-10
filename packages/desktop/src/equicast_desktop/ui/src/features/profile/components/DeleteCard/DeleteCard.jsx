import { useState } from 'react';
import { deleteAccount } from '../../../../api/users/index.js';
import { PasswordInput } from '../../../../shared/components/PasswordInput/PasswordInput.jsx';
import { messageOf } from '../../utils/messageOf.js';

/** @typedef {import('react').SyntheticEvent<HTMLFormElement>} FormEvent */

/**
 * Permanently remove the account after confirming the password.
 * @param {{ onDeleted: () => void }} props
 */
export function DeleteCard({ onDeleted }) {
  const [confirming, setConfirming] = useState(false);
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  /** @param {FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      await deleteAccount(password);
      onDeleted();
    } catch (err) {
      setError(messageOf(err));
      setBusy(false);
    }
  }

  return (
    <form
      className="profile-card profile-card-wide"
      aria-labelledby="delete-account-title"
      onSubmit={submit}
    >
      <h2 id="delete-account-title" className="profile-card-title">
        Delete account
      </h2>
      <p className="muted">This permanently removes your account and cannot be undone.</p>
      {confirming ? (
        <>
          <label htmlFor="profile-delete-password">
            Enter your password to confirm
            <PasswordInput
              id="profile-delete-password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>
          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}
          <div className="profile-actions">
            <button type="submit" className="settings-delete" disabled={busy}>
              Delete my account
            </button>
            <button
              type="button"
              className="profile-link"
              onClick={() => {
                setConfirming(false);
                setPassword('');
                setError('');
              }}
            >
              Cancel
            </button>
          </div>
        </>
      ) : (
        <div className="profile-actions">
          <button type="button" className="settings-delete" onClick={() => setConfirming(true)}>
            Delete account
          </button>
        </div>
      )}
    </form>
  );
}
