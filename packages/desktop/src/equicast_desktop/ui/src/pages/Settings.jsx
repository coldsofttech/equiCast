import { useState } from 'react';
import { deleteAccount, updateSettings } from '../api.js';

const CURRENCIES = [
  ['GBP', 'GBP — British pound'],
  ['USD', 'USD — US dollar'],
  ['EUR', 'EUR — Euro'],
  ['INR', 'INR — Indian rupee'],
];
const TRANSACTION_TYPES = [
  ['average_cost', 'Average cost'],
  ['per_transaction', 'Per-transaction'],
];
const TAX_RESIDENCIES = [['UK', 'UK']];
const INCOME_TAX_BANDS = [
  ['basic', 'Basic rate (20%)'],
  ['higher', 'Higher rate (40%)'],
  ['additional', 'Additional rate (45%)'],
];

function Select({ label, value, options, onChange }) {
  return (
    <label>
      {label}
      <span className="login-field">
        <select value={value} onChange={onChange}>
          {options.map(([id, text]) => (
            <option key={id} value={id}>
              {text}
            </option>
          ))}
        </select>
      </span>
    </label>
  );
}

/** Default currency, cost method and tax details, plus deleting the account. */
export function Settings({ user, onSaved, onDeleted }) {
  const [currency, setCurrency] = useState(user.currency);
  const [transactionType, setTransactionType] = useState(user.transaction_type);
  const [taxResidency, setTaxResidency] = useState(user.tax_residency);
  const [incomeTaxBand, setIncomeTaxBand] = useState(user.income_tax_band);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [password, setPassword] = useState('');
  const [deleteError, setDeleteError] = useState('');

  const edit = (setter) => (event) => {
    setter(event.target.value);
    setSaved(false);
  };

  async function submit(event) {
    event.preventDefault();
    setError('');
    setSaved(false);
    setBusy(true);
    try {
      const updated = await updateSettings(user.id, {
        currency,
        transaction_type: transactionType,
        tax_residency: taxResidency,
        income_tax_band: incomeTaxBand,
      });
      onSaved(updated);
      setSaved(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function remove(event) {
    event.preventDefault();
    setDeleteError('');
    setBusy(true);
    try {
      await deleteAccount(user.id, password);
      onDeleted();
    } catch (err) {
      setDeleteError(err.message);
      setBusy(false);
    }
  }

  return (
    <section className="profile" aria-labelledby="settings-title">
      <h2 id="settings-title" className="eyebrow">
        Settings
      </h2>
      <h1 className="page-title">Your settings</h1>
      <p className="muted">Choose how equiCast shows and works out your numbers.</p>
      <div className="settings-layout">
      <form className="profile-card" onSubmit={submit}>
        <Select label="Default currency" value={currency} options={CURRENCIES} onChange={edit(setCurrency)} />
        <Select
          label="Transaction type"
          value={transactionType}
          options={TRANSACTION_TYPES}
          onChange={edit(setTransactionType)}
        />
        <div className="profile-row">
          <Select
            label="Tax residency"
            value={taxResidency}
            options={TAX_RESIDENCIES}
            onChange={edit(setTaxResidency)}
          />
          <Select
            label="Income tax band"
            value={incomeTaxBand}
            options={INCOME_TAX_BANDS}
            onChange={edit(setIncomeTaxBand)}
          />
        </div>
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

      <form className="profile-card settings-danger" onSubmit={remove}>
        <h3 className="settings-danger-title">Delete account</h3>
        <p className="muted">
          This permanently removes your account and cannot be undone.
        </p>
        {confirming ? (
          <>
            <label>
              Enter your password to confirm
              <span className="login-field">
                <input
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
              </span>
            </label>
            {deleteError && (
              <p className="login-error" role="alert">
                {deleteError}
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
                  setDeleteError('');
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
      </div>
    </section>
  );
}
