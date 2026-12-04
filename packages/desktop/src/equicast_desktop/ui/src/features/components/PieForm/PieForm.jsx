import { useId, useState } from 'react';
import { IconPicker } from '../../../icons/IconPicker.jsx';
import { PIE_ICONS } from '../../../icons/helpers/iconSets.js';

/** The form shown in the Add Pie drawer. It is mounted only while the drawer is open. */
export function PieForm({ submitLabel, onSubmit }) {
  const iconLabelId = useId();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [icon, setIcon] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      await onSubmit({ name, description, icon: icon || null });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form className="drawer-form" onSubmit={submit}>
      <p className="muted">Fields marked * are required.</p>
      <label>
        <span>
          Name{' '}
          <span className="required-mark" aria-hidden="true">
            *
          </span>
        </span>
        <span className="login-field">
          <input
            type="text"
            required
            maxLength={100}
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
        </span>
      </label>
      <label>
        Description
        <span className="login-field">
          <input
            type="text"
            maxLength={500}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
          />
        </span>
      </label>
      <div className="drawer-field">
        <span id={iconLabelId}>Icon</span>
        <IconPicker icons={PIE_ICONS} value={icon} onChange={setIcon} labelledBy={iconLabelId} />
      </div>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="profile-actions">
        <button type="submit" className="login-submit profile-save" disabled={busy}>
          {submitLabel}
        </button>
      </div>
    </form>
  );
}
