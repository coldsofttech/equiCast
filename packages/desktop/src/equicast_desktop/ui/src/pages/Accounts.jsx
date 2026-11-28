import { useCallback, useEffect, useId, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { createAccount, listAccounts } from '../api.js';
import { AccountIcon } from '../components/accountIcons.jsx';
import { Drawer } from '../components/Drawer.jsx';
import { EmptyState } from '../components/EmptyState.jsx';
import { IconPicker } from '../components/IconPicker.jsx';

const ACCOUNT_TYPES = [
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

/** The form shown in the drawer. It is mounted only while the drawer is open, so it starts empty. */
function AccountForm({ userId, onCreated }) {
  const wide = useWideScreen();
  const iconLabelId = useId();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [accountType, setAccountType] = useState(ACCOUNT_TYPES[0][0]);
  const [vendor, setVendor] = useState('');
  const [icon, setIcon] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      onCreated(
        await createAccount(userId, {
          name,
          description,
          account_type: accountType,
          vendor,
          icon: icon || null,
        }),
      );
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
        <IconPicker value={icon} onChange={setIcon} labelledBy={iconLabelId} />
      </div>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div className="profile-actions">
        <button type="submit" className="login-submit profile-save" disabled={busy}>
          Create account
        </button>
      </div>
    </form>
  );
}

/** The user's investment accounts. New ones are added from a side drawer. */
export function Accounts({ user, balancesHidden = false }) {
  const location = useLocation();
  const money = (amount) =>
    new Intl.NumberFormat(undefined, { style: 'currency', currency: user.currency || 'GBP' }).format(
      amount,
    );
  const [accounts, setAccounts] = useState([]);
  const [loadError, setLoadError] = useState('');
  const [drawerOpen, setDrawerOpen] = useState(Boolean(location.state?.create));
  const closeDrawer = useCallback(() => setDrawerOpen(false), []);

  useEffect(() => {
    let current = true;
    listAccounts(user.id)
      .then((items) => {
        if (current) setAccounts(items);
      })
      .catch((err) => {
        if (current) setLoadError(err.message);
      });
    return () => {
      current = false;
    };
  }, [user.id]);

  return (
    <section className="profile" aria-labelledby="accounts-page-title">
      <h2 id="accounts-page-title" className="eyebrow">
        Accounts
      </h2>
      <div className="page-heading">
        <h1 className="page-title">Your accounts</h1>
        <button type="button" className="button-primary" onClick={() => setDrawerOpen(true)}>
          Create account
        </button>
      </div>
      <p className="muted">Track your ISAs, GIAs and pensions.</p>

      <div className="profile-card">
        {loadError && (
          <p className="login-error" role="alert">
            {loadError}
          </p>
        )}
        {accounts.length === 0 && !loadError ? (
          <EmptyState
            title="No accounts yet"
            description="Create an account to start tracking pies and holdings against it."
          />
        ) : (
          <ul className="account-list">
            {accounts.map((account) => (
              <li key={account.id} className="account-card">
                <div className="account-card-summary">
                  <AccountIcon name={account.icon} />
                  <span>
                    <strong>{account.name}</strong>{' '}
                    <span className="chip">{account.account_type}</span>
                    {account.vendor && <span className="muted"> {account.vendor}</span>}
                    {account.description && (
                      <span className="account-card-meta muted">{account.description}</span>
                    )}
                  </span>
                </div>
                <dl className="account-card-stats">
                  <div>
                    <dt>Total value</dt>
                    <dd>{balancesHidden ? '••••••' : money(0)}</dd>
                  </div>
                  <div>
                    <dt>Profit / loss</dt>
                    <dd>{balancesHidden ? '••••••' : `+${money(0)}`}</dd>
                  </div>
                  <div>
                    <dt>Profit / loss %</dt>
                    <dd>{balancesHidden ? '••••' : '+0.0%'}</dd>
                  </div>
                  <div>
                    <dt>Pies</dt>
                    <dd>0</dd>
                  </div>
                  <div>
                    <dt>Holdings</dt>
                    <dd>0</dd>
                  </div>
                </dl>
              </li>
            ))}
          </ul>
        )}
      </div>

      <Drawer open={drawerOpen} title="Create account" onClose={closeDrawer}>
        <AccountForm
          userId={user.id}
          onCreated={(created) => {
            setAccounts((items) => [...items, created]);
            closeDrawer();
          }}
        />
      </Drawer>
    </section>
  );
}
