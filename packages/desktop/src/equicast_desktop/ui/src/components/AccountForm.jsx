import { useEffect, useId, useState } from 'react';
import { IconPicker } from './IconPicker.jsx';
import { ACCOUNT_ICONS } from './icons.jsx';

export const ACCOUNT_TYPES = [
  ['ISA', 'Individual Savings Account'],
  ['GIA', 'General Investment Account'],
  ['SIPP', 'Self-Invested Personal Pension'],
  ['LISA', 'Lifetime Individual Savings Account'],
  ['JISA', 'Junior Individual Savings Account'],
];
const WIDE_QUERY = '(min-width: 1100px)';

/** True while the window is wide enough to spell account types out in full. */
function useWideScreen() {
  const [wide, setWide] = useState(() => window.matchMedia(WIDE_QUERY).matches);
  useEffect(() => {
    const query = window.matchMedia(WIDE_QUERY);
    const update = () => setWide(query.matches);
    query.addEventListener('change', update);
    return () => query.removeEventListener('change', update);
  }, []);
  return wide;
}

/** Marks a mandatory field; the input's own `required` tells assistive technology. */
function Required() {
  return (
    <span className="required-mark" aria-hidden="true">
      *
    </span>
  );
}

/** The form shown in the drawer. It is mounted only while the drawer is open, so it starts from `account`. */
export function AccountForm({ account, submitLabel, onSubmit }) {
  const wide = useWideScreen();
  const iconLabelId = useId();
  const [name, setName] = useState(account?.name ?? '');
  const [description, setDescription] = useState(account?.description ?? '');
  const [accountType, setAccountType] = useState(account?.account_type ?? ACCOUNT_TYPES[0][0]);
  const [vendor, setVendor] = useState(account?.vendor ?? '');
  const [icon, setIcon] = useState(account?.icon ?? '');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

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
      setError(err.message);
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
      <label>
        <span>
          Account type <Required />
        </span>
        <span className="login-field">
          <select
            required
            value={accountType}
            title={ACCOUNT_TYPES.find(([code]) => code === accountType)?.[1]}
            onChange={(event) => setAccountType(event.target.value)}
          >
            {ACCOUNT_TYPES.map(([code, fullName]) => (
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
            maxLength={100}
            value={vendor}
            onChange={(event) => setVendor(event.target.value)}
          />
        </span>
      </label>
      <div className="drawer-field">
        <span id={iconLabelId}>Icon</span>
        <IconPicker icons={ACCOUNT_ICONS} value={icon} onChange={setIcon} labelledBy={iconLabelId} />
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
