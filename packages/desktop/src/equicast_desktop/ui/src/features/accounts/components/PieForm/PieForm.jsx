import { useId, useState } from 'react';
import { IconPicker } from '../../../../icons/IconPicker.jsx';
import { PIE_ICONS } from '../../../../icons/helpers/iconSets.js';
import config from '../../../../config/config.json';

const NAME_MAX = config.accounts.nameMaxLength;
const DESCRIPTION_MAX = config.accounts.descriptionMaxLength;

/**
 * The form shown in the Add Pie and Edit pie drawers. It is mounted only while the drawer is open.
 * @param {object} props
 * @param {string} props.submitLabel
 * @param {{name: string, description: string, icon: string | null}} [props.initial] The pie being
 *   edited; the form starts empty without it.
 * @param {(values: {name: string, description: string, icon: string | null}) => Promise<void>} props.onSubmit
 */
export function PieForm({ submitLabel, initial, onSubmit }) {
  const iconLabelId = useId();
  const [name, setName] = useState(initial?.name || '');
  const [description, setDescription] = useState(initial?.description || '');
  const [icon, setIcon] = useState(initial?.icon || '');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  /** @param {import('react').FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      await onSubmit({ name, description, icon: icon || null });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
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
            maxLength={NAME_MAX}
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
            maxLength={DESCRIPTION_MAX}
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
