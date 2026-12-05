import './Profile.css';
import config from '../../../../config/config.json';
import { useEffect, useState } from 'react';
import {
  changePassword,
  deleteAccount,
  getRecovery,
  setRecovery,
  updateProfile,
} from '../../../../api/users/index.js';
import { PasswordInput } from '../../../../shared/components/PasswordInput/PasswordInput.jsx';
import {
  RecoveryQuestions,
  emptyChoices,
} from '../../../../shared/components/RecoveryQuestions/RecoveryQuestions.jsx';
import { useRecoveryQuestions } from '../../../../hooks/useRecoveryQuestions.js';

/** @typedef {{ id: number, username: string, currency?: string, first_name?: string, last_name?: string, picture?: string | null, screener_show_all?: boolean }} ProfileUser */
/** @typedef {import('react').ChangeEvent<HTMLInputElement>} InputEvent */
/** @typedef {import('react').SyntheticEvent<HTMLFormElement>} FormEvent */

/**
 * @param {unknown} err
 * @returns {string}
 */
const messageOf = (err) => (err instanceof Error ? err.message : String(err));

/**
 * Scales an image file down to a PNG data URL so it stays small to store.
 * @param {File} file
 * @returns {Promise<string>}
 */
async function resizePicture(file) {
  let image;
  try {
    image = await createImageBitmap(file);
  } catch {
    throw new Error('That file is not an image we can read');
  }
  const scale = Math.min(1, config.profile.pictureSize / Math.max(image.width, image.height));
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.round(image.width * scale));
  canvas.height = Math.max(1, Math.round(image.height * scale));
  const context = canvas.getContext('2d');
  if (!context) throw new Error('That file is not an image we can read');
  context.drawImage(image, 0, 0, canvas.width, canvas.height);
  image.close();
  return canvas.toDataURL('image/png');
}

/**
 * Edit first name, last name, username and profile picture, and delete the account.
 * @param {{ user: ProfileUser, onSaved: (user: ProfileUser) => void, onDeleted: () => void }} props
 */
export function Profile({ user, onSaved, onDeleted }) {
  const [username, setUsername] = useState(user.username);
  const [firstName, setFirstName] = useState(user.first_name || '');
  const [lastName, setLastName] = useState(user.last_name || '');
  const [picture, setPicture] = useState(user.picture || null);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  /** @param {InputEvent} event */
  async function choosePicture(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    setError('');
    setSaved(false);
    try {
      setPicture(await resizePicture(file));
    } catch (err) {
      setError(messageOf(err));
    }
  }

  /** @param {FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setSaved(false);
    setBusy(true);
    try {
      const updated = await updateProfile(user.id, {
        username,
        first_name: firstName,
        last_name: lastName,
        picture,
      });
      onSaved(updated);
      setSaved(true);
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  /** @param {(value: string) => void} setter */
  const edit = (setter) => /** @param {InputEvent} event */ (event) => {
    setter(event.target.value);
    setSaved(false);
  };

  const initials = (firstName[0] || '') + (lastName[0] || '') || username[0] || '';

  return (
    <section className="profile" aria-labelledby="profile-title">
      <h2 id="profile-title" className="eyebrow">
        Profile
      </h2>
      <h1 className="page-title">Your profile</h1>
      <p className="muted">Update how you appear in equiCast.</p>
      <div className="profile-layout">
        <form className="profile-card" onSubmit={submit}>
          <div className="profile-picture">
            <span
              className="avatar profile-avatar"
              aria-hidden="true"
              style={picture ? { backgroundImage: `url(${picture})` } : undefined}
            >
              {!picture && <span className="profile-initials">{initials.toUpperCase()}</span>}
            </span>
            <div className="profile-picture-actions">
              <label className="profile-button">
                Change photo
                <input
                  className="visually-hidden"
                  type="file"
                  accept={config.profile.pictureTypes.join(',')}
                  onChange={choosePicture}
                />
              </label>
              {picture && (
                <button type="button" className="profile-link" onClick={() => setPicture(null)}>
                  Remove
                </button>
              )}
              <p className="muted profile-hint">PNG, JPEG or WebP.</p>
            </div>
          </div>
          <div className="profile-row">
            <label>
              First name
              <span className="login-field">
                <input
                  type="text"
                  autoComplete="given-name"
                  value={firstName}
                  onChange={edit(setFirstName)}
                />
              </span>
            </label>
            <label>
              Last name
              <span className="login-field">
                <input
                  type="text"
                  autoComplete="family-name"
                  value={lastName}
                  onChange={edit(setLastName)}
                />
              </span>
            </label>
          </div>
          <label>
            Username
            <span className="login-field">
              <input
                type="text"
                autoComplete="username"
                required
                value={username}
                onChange={edit(setUsername)}
              />
            </span>
          </label>
          {error && (
            <p className="login-error" role="alert">
              {error}
            </p>
          )}
          <div className="profile-actions">
            <button type="submit" className="login-submit profile-save" disabled={busy}>
              Save changes
            </button>
            {saved && (
              <p className="profile-saved" role="status">
                Saved
              </p>
            )}
          </div>
        </form>
        <PasswordCard userId={user.id} />
        <RecoveryCard userId={user.id} />
        <DeleteCard userId={user.id} onDeleted={onDeleted} />
      </div>
    </section>
  );
}

/**
 * Permanently remove the account after confirming the password.
 * @param {{ userId: number, onDeleted: () => void }} props
 */
function DeleteCard({ userId, onDeleted }) {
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
      await deleteAccount(userId, password);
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

/**
 * Set or change the security questions used to reset a forgotten password.
 * @param {{ userId: number }} props
 */
function RecoveryCard({ userId }) {
  const { sets, error: setsError } = useRecoveryQuestions();
  const [choices, setChoices] = useState(emptyChoices);
  const [configured, setConfigured] = useState(false);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    getRecovery(userId)
      .then((body) => {
        if (!active || body.questions.length === 0) return;
        setConfigured(true);
        const questions = /** @type {number[]} */ (body.questions);
        setChoices(questions.map((question) => ({ question, answer: '' })));
      })
      .catch((err) => active && setError(messageOf(err)));
    return () => {
      active = false;
    };
  }, [userId]);

  /** @param {FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setSaved(false);
    setBusy(true);
    try {
      await setRecovery(userId, choices);
      setConfigured(true);
      setSaved(true);
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      className="profile-card profile-card-wide"
      aria-labelledby="recovery-title"
      onSubmit={submit}
    >
      <h2 id="recovery-title" className="profile-card-title">
        Security questions
      </h2>
      <p className="muted">
        {configured
          ? 'Your questions are set. Enter the answers again to change them.'
          : 'Not set up yet. Add them so you can reset your password if you forget it.'}
      </p>
      {sets.length > 0 && <RecoveryQuestions sets={sets} value={choices} onChange={setChoices} />}
      {(error || setsError) && (
        <p className="login-error" role="alert">
          {error || setsError}
        </p>
      )}
      <div className="profile-actions">
        <button type="submit" className="login-submit profile-save" disabled={busy}>
          Save questions
        </button>
        {saved && (
          <p className="profile-saved" role="status">
            Security questions saved
          </p>
        )}
      </div>
    </form>
  );
}

/**
 * Change the account password after confirming the current one.
 * @param {{ userId: number }} props
 */
function PasswordCard({ userId }) {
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
      await changePassword(userId, current, next);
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
