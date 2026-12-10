import { useId, useState } from 'react';
import config from '../../../../config/config.json';
import { WATCHLIST_ICONS } from '../../../../icons/helpers/iconSets.js';
import { IconPicker } from '../../../../icons/IconPicker.jsx';
import { Required } from '../../../../shared/components/Required/Required.jsx';

const { nameMaxLength, descriptionMaxLength } = config.watchlists;

/**
 * Names a new watchlist, or edits one.
 * @param {object} props
 * @param {{ name?: string, description?: string, icon?: string | null }} [props.initial]
 * @param {string} props.submitLabel
 * @param {(details: { name: string, description: string, icon: string | null }) => Promise<unknown>} props.onSubmit
 */
export function WatchlistForm({ initial, submitLabel, onSubmit }) {
  const iconLabelId = useId();
  const [name, setName] = useState(initial?.name ?? '');
  const [description, setDescription] = useState(initial?.description ?? '');
  const [icon, setIcon] = useState(initial?.icon ?? '');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  /** @param {import('react').FormEvent} event */
  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      await onSubmit({ name, description, icon: icon || null });
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  };

  return (
    <form className="drawer-form" onSubmit={submit}>
      <p className="muted">Fields marked * are required.</p>
      <label>
        <span>
          Name <Required />
        </span>
        <span className="login-field">
          <input
            type="text"
            required
            maxLength={nameMaxLength}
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
            maxLength={descriptionMaxLength}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
          />
        </span>
      </label>
      <div className="drawer-field">
        <span id={iconLabelId}>Icon</span>
        <IconPicker
          icons={WATCHLIST_ICONS}
          value={icon}
          onChange={setIcon}
          labelledBy={iconLabelId}
        />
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
