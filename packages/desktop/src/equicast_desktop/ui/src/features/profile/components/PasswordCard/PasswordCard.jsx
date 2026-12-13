import config from '../../../../config/config.json';
import { useState } from 'react';
import { changePassword } from '../../../../api/users/index.js';
import { PasswordInput } from '../../../../shared/components/PasswordInput/PasswordInput.jsx';
import { messageOf } from '../../utils/messageOf.js';

/** @typedef {import('react').ChangeEvent<HTMLInputElement>} InputEvent */
/** @typedef {import('react').SyntheticEvent<HTMLFormElement>} FormEvent */

/**
 * Change the account password after confirming the current one.
 */
export function PasswordCard() {
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  /** @param {(value: string) => void} setter */
  const edit = (setter) => /** @param {InputEvent} event */ (event) => {
    setter(event.target.value);
    setSaved(false);
  };

  /** @param {FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setSaved(false);
    if (next !== confirm) {
      setError('The new passwords do not match');
      return;
    }
    setBusy(true);
    try {
      await changePassword(current, next);
      setCurrent('');
      setNext('');
      setConfirm('');
      setSaved(true);
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="profile-card" aria-labelledby="password-title" onSubmit={submit}>
      <h2 id="password-title" className="profile-card-title">
        Change password
      </h2>
      <label htmlFor="profile-current-password">
        Current password
        <PasswordInput
          id="profile-current-password"
          autoComplete="current-password"
          required
          value={current}
          onChange={edit(setCurrent)}
        />
      </label>
      <div className="profile-row">
        <label htmlFor="profile-new-password">
          New password
          <PasswordInput
            id="profile-new-password"
            autoComplete="new-password"
            required
            minLength={config.profile.passwordMinLength}
            value={next}
            onChange={edit(setNext)}
          />
        </label>
        <label htmlFor="profile-confirm-password">
          Confirm new password
          <PasswordInput
            id="profile-confirm-password"
            autoComplete="new-password"
            required
            minLength={config.profile.passwordMinLength}
            value={confirm}
            onChange={edit(setConfirm)}
          />
        </label>
      </div>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="profile-actions">
        <button type="submit" className="login-submit profile-save" disabled={busy}>
          Update password
        </button>
        {saved && (
          <p className="profile-saved" role="status">
            Password updated
          </p>
        )}
      </div>
    </form>
  );
}
