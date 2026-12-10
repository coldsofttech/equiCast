import { useId, useState } from 'react';
import { IconPicker } from '../../../../icons/IconPicker.jsx';
import { useAccountTypes } from '../../../../api/accounts/index.js';
import { ACCOUNT_ICONS } from '../../../../icons/helpers/iconSets.js';
import config from '../../../../config/config.json';
import { useMediaQuery } from '../../../../hooks/useMediaQuery.js';

const WIDE_QUERY = config.layout.wideQuery;
const NAME_MAX = config.accounts.nameMaxLength;
const DESCRIPTION_MAX = config.accounts.descriptionMaxLength;

/** Marks a mandatory field; the input's own `required` tells assistive technology. */
function Required() {
  return (
    <span className="required-mark" aria-hidden="true">
      *
    </span>
  );
}

/**
 * The form shown in the drawer. It is mounted only while the drawer is open, so it starts from `account`.
 * @param {object} props
 * @param {{ name?: string, description?: string, account_type?: string, vendor?: string, icon?: string }} [props.account]
 * @param {string} props.submitLabel
 * @param {(values: {name: string, description: string, account_type: string, vendor: string, icon: string | null}) => Promise<void>} props.onSubmit
 */
export function AccountForm({ account, submitLabel, onSubmit }) {
  // Wide enough to spell account types out in full.
  const wide = useMediaQuery(WIDE_QUERY);
  const iconLabelId = useId();
  const [name, setName] = useState(account?.name ?? '');
  const [description, setDescription] = useState(account?.description ?? '');
  const accountTypes = useAccountTypes();
  const [chosenType, setAccountType] = useState(account?.account_type ?? null);
  const accountType = chosenType ?? accountTypes[0]?.code ?? '';
  const [vendor, setVendor] = useState(account?.vendor ?? '');
  const [icon, setIcon] = useState(account?.icon ?? '');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  /** @param {import('react').FormEvent} event */
  async function submit(event) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      await onSubmit({
        name,
        description,
        account_type: accountType,
        vendor,
        icon: icon || null,
      });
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
          Name <Required />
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
      <label>
        <span>
          Account type <Required />
        </span>
        <span className="login-field">
          <select
            required
            value={accountType}
            title={accountTypes.find(({ code }) => code === accountType)?.name}
            onChange={(event) => setAccountType(event.target.value)}
          >
            {accountTypes.map(({ code, name: fullName }) => (
              <option key={code} value={code} title={fullName}>
                {wide ? `${code} — ${fullName}` : code}
              </option>
            ))}
          </select>
        </span>
      </label>
      <label>
        Vendor
        <span className="login-field">
          <input
            type="text"
            maxLength={NAME_MAX}
            value={vendor}
            onChange={(event) => setVendor(event.target.value)}
          />
        </span>
      </label>
      <div className="drawer-field">
        <span id={iconLabelId}>Icon</span>
        <IconPicker
          icons={ACCOUNT_ICONS}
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
