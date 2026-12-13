import config from '../../../../config/config.json';
import { useState } from 'react';
import { updateProfile } from '../../../../api/users/index.js';
import { messageOf } from '../../utils/messageOf.js';
import { resizePicture } from '../../utils/resizePicture.js';

/** @typedef {{ id: number, username: string, currency?: string, first_name?: string, last_name?: string, picture?: string | null, screener_show_all?: boolean }} ProfileUser */
/** @typedef {import('react').ChangeEvent<HTMLInputElement>} InputEvent */
/** @typedef {import('react').SyntheticEvent<HTMLFormElement>} FormEvent */

/**
 * Edit first name, last name, username and profile picture.
 * @param {{ user: ProfileUser, onSaved: (user: ProfileUser) => void }} props
 */
export function DetailsCard({ user, onSaved }) {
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
      const updated = await updateProfile({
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
            <button
              type="button"
              className="profile-link"
              onClick={() => {
                setPicture(null);
                setSaved(false);
              }}
            >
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
  );
}
