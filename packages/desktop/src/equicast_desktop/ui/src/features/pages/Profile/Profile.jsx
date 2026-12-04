import './Profile.css';
import { useEffect, useState } from 'react';
import { changePassword, getRecovery, setRecovery, updateProfile } from '../../../api/users/index.js';
import { PasswordInput } from '../../components/PasswordInput/PasswordInput.jsx';
import {
  RecoveryQuestions,
  emptyChoices,
} from '../../components/RecoveryQuestions/RecoveryQuestions.jsx';
import { useRecoveryQuestions } from '../../../hooks/useRecoveryQuestions.js';

const PICTURE_SIZE = 256;

/** Scales an image file down to a PNG data URL so it stays small to store. */
async function resizePicture(file) {
  let image;
  try {
    image = await createImageBitmap(file);
  } catch {
    throw new Error('That file is not an image we can read');
  }
  const scale = Math.min(1, PICTURE_SIZE / Math.max(image.width, image.height));
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.round(image.width * scale));
  canvas.height = Math.max(1, Math.round(image.height * scale));
  canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
  image.close();
  return canvas.toDataURL('image/png');
}

/** Edit first name, last name, username and profile picture. */
export function Profile({ user, onSaved }) {
  const [username, setUsername] = useState(user.username);
  const [firstName, setFirstName] = useState(user.first_name || '');
  const [lastName, setLastName] = useState(user.last_name || '');
  const [picture, setPicture] = useState(user.picture || null);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  async function choosePicture(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    setError('');
    setSaved(false);
    try {
      setPicture(await resizePicture(file));
    } catch (err) {
      setError(err.message);
    }
  }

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
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const edit = (setter) => (event) => {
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
                accept="image/png,image/jpeg,image/webp"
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
              <input type="text" autoComplete="given-name" value={firstName} onChange={edit(setFirstName)} />
            </span>
          </label>
          <label>
            Last name
            <span className="login-field">
              <input type="text" autoComplete="family-name" value={lastName} onChange={edit(setLastName)} />
            </span>
          </label>
        </div>
        <label>
          Username
          <span className="login-field">
            <input type="text" autoComplete="username" required value={username} onChange={edit(setUsername)} />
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
      </div>
    </section>
  );
}

/** Set or change the security questions used to reset a forgotten password. */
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
        setChoices(body.questions.map((question) => ({ question, answer: '' })));
      })
      .catch((err) => active && setError(err.message));
    return () => {
      active = false;
    };
  }, [userId]);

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
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="profile-card profile-card-wide" aria-labelledby="recovery-title" onSubmit={submit}>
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

/** Change the account password after confirming the current one. */
function PasswordCard({ userId }) {
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  const edit = (setter) => (event) => {
    setter(event.target.value);
    setSaved(false);
  };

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
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="profile-card" aria-labelledby="password-title" onSubmit={submit}>
      <h2 id="password-title" className="profile-card-title">
        Change password
      </h2>
      <label>
        Current password
        <PasswordInput
          autoComplete="current-password"
          required
          value={current}
          onChange={edit(setCurrent)}
        />
      </label>
      <div className="profile-row">
        <label>
          New password
          <PasswordInput
            autoComplete="new-password"
            required
            minLength={8}
            value={next}
            onChange={edit(setNext)}
          />
        </label>
        <label>
          Confirm new password
          <PasswordInput
            autoComplete="new-password"
            required
            minLength={8}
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
