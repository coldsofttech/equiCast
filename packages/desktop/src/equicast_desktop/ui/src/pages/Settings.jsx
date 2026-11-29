import { useState } from 'react';
import { deleteAccount, refreshCommunityIsins, resetCache, updateSettings } from '../api.js';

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

const PROVIDERS = [['yahoo_finance', 'Yahoo Finance']];
const NEWS_DAYS = [7, 14, 30, 60, 90].map((days) => [String(days), `Last ${days} days`]);

function Select({ label, value, options, onChange, disabled = false }) {
  return (
    <label>
      {label}
      <span className="login-field">
        <select value={value} onChange={onChange} disabled={disabled}>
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
  const [newsDays, setNewsDays] = useState(String(user.news_days ?? 30));
  const [provider, setProvider] = useState(user.market_provider ?? PROVIDERS[0][0]);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [password, setPassword] = useState('');
  const [deleteError, setDeleteError] = useState('');
  const [resettingCache, setResettingCache] = useState(false);
  const [cacheStatus, setCacheStatus] = useState('');
  const [cacheError, setCacheError] = useState('');

  const [isinStatus, setIsinStatus] = useState('');
  const [isinError, setIsinError] = useState('');

  async function refreshIsins() {
    setIsinError('');
    setIsinStatus('');
    setBusy(true);
    try {
      const { updated } = await refreshCommunityIsins();
      setIsinStatus(updated ? 'Community list updated' : 'Community list is up to date');
    } catch (err) {
      setIsinError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function clearCache() {
    setCacheError('');
    setCacheStatus('');
    setBusy(true);
    try {
      await resetCache();
      setCacheStatus('Cache reset');
      setResettingCache(false);
    } catch (err) {
      setCacheError(err.message);
    } finally {
      setBusy(false);
    }
  }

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
        news_days: Number(newsDays),
        market_provider: provider,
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
      <form className="settings-main" onSubmit={submit}>
      <div className="profile-card">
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
      </div>

      <div className="profile-card" role="group" aria-labelledby="market-title">
        <h3 id="market-title" className="settings-danger-title">
          Market data
        </h3>
        <Select
          label="Provider"
          value={provider}
          options={PROVIDERS}
          onChange={edit(setProvider)}
          disabled={PROVIDERS.length === 1}
        />
        <Select
          label="News shown on holdings"
          value={newsDays}
          options={NEWS_DAYS}
          onChange={edit(setNewsDays)}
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

      <div className="settings-side">
      <section className="profile-card settings-danger" aria-labelledby="reset-cache-title">
        <h3 id="reset-cache-title" className="settings-danger-title">
          Reset cache
        </h3>
        <p className="muted">
          Deletes the market data stored on this computer. It is downloaded again when needed.
        </p>
        {cacheError && (
          <p className="login-error" role="alert">
            {cacheError}
          </p>
        )}
        <div className="profile-actions">
          {resettingCache ? (
            <>
              <button type="button" className="settings-delete" disabled={busy} onClick={clearCache}>
                Yes, reset cache
              </button>
              <button
                type="button"
                className="profile-link"
                onClick={() => setResettingCache(false)}
              >
                Cancel
              </button>
            </>
          ) : (
            <button
              type="button"
              className="settings-delete"
              onClick={() => {
                setCacheStatus('');
                setResettingCache(true);
              }}
            >
              Reset cache
            </button>
          )}
          {cacheStatus && (
            <p className="profile-saved" role="status">
              {cacheStatus}
            </p>
          )}
        </div>
      </section>

      <section className="profile-card" aria-labelledby="community-isins-title">
        <h3 id="community-isins-title">Community ISIN list</h3>
        <p className="muted">
          ISINs the community has filled in, used when your market provider has none. It is
          refreshed each time the app starts.
        </p>
        {isinError && (
          <p className="login-error" role="alert">
            {isinError}
          </p>
        )}
        <div className="profile-actions">
          <button type="button" className="profile-link" disabled={busy} onClick={refreshIsins}>
            Refresh now
          </button>
          {isinStatus && (
            <p className="profile-saved" role="status">
              {isinStatus}
            </p>
          )}
        </div>
      </section>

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
      </div>
    </section>
  );
}
