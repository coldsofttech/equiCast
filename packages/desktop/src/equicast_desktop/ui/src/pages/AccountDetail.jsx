import { useCallback, useEffect, useState } from 'react';
import { BsPencil, BsTrash } from 'react-icons/bs';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { getAccount, removeAccount, updateAccount } from '../api.js';
import { AccountForm } from '../components/AccountForm.jsx';
import { AccountIcon } from '../components/accountIcons.jsx';
import { Drawer } from '../components/Drawer.jsx';
import { EmptyState } from '../components/EmptyState.jsx';

/** One investment account: its totals, its pies and holdings, and where to edit or delete it. */
export function AccountDetail({ user, balancesHidden = false }) {
  const { accountId } = useParams();
  const navigate = useNavigate();
  const money = (amount) =>
    new Intl.NumberFormat(undefined, { style: 'currency', currency: user.currency || 'GBP' }).format(
      amount,
    );
  const [account, setAccount] = useState(null);
  const [loadError, setLoadError] = useState('');
  const [editing, setEditing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [deleteError, setDeleteError] = useState('');
  const [busy, setBusy] = useState(false);
  const closeEditor = useCallback(() => setEditing(false), []);
  const closeConfirm = useCallback(() => {
    setConfirming(false);
    setDeleteError('');
  }, []);

  useEffect(() => {
    let current = true;
    setAccount(null);
    setLoadError('');
    getAccount(user.id, accountId)
      .then((item) => {
        if (current) setAccount(item);
      })
      .catch((err) => {
        if (current) setLoadError(err.message);
      });
    return () => {
      current = false;
    };
  }, [user.id, accountId]);

  async function remove() {
    setDeleteError('');
    setBusy(true);
    try {
      await removeAccount(user.id, account.id);
      navigate('/accounts', { replace: true });
    } catch (err) {
      setDeleteError(err.message);
      setBusy(false);
    }
  }

  if (loadError) {
    return (
      <section className="profile">
        <p className="login-error" role="alert">
          {loadError}
        </p>
        <Link to="/accounts">Back to accounts</Link>
      </section>
    );
  }
  if (!account) return <section className="profile" aria-busy="true" />;

  const hidden = '••••••';
  return (
    <section className="profile" aria-labelledby="account-title">
      <div className="page-heading">
        <div className="account-card-summary">
          <AccountIcon name={account.icon} />
          <div>
            <h2 className="eyebrow">Account</h2>
            <h1 id="account-title" className="page-title">
              {account.name}
            </h1>
            <span className="chip">{account.account_type}</span>
            {account.vendor && <span className="muted"> {account.vendor}</span>}
            {account.description && <p className="muted">{account.description}</p>}
          </div>
        </div>
        <div className="account-actions">
          <button
            type="button"
            className="icon-button icon-button-danger"
            aria-label="Delete account"
            title="Delete account"
            onClick={() => setConfirming(true)}
          >
            <BsTrash aria-hidden="true" />
          </button>
          <button
            type="button"
            className="icon-button"
            aria-label="Edit account"
            title="Edit account"
            onClick={() => setEditing(true)}
          >
            <BsPencil aria-hidden="true" />
          </button>
        </div>
      </div>

      <dl className="account-summary">
        <div className="profile-card">
          <dt>Value</dt>
          <dd className="account-summary-value">{balancesHidden ? hidden : money(0)}</dd>
          <dd className="muted">Invested {balancesHidden ? hidden : money(0)}</dd>
        </div>
        <div className="profile-card">
          <dt>Profit / loss</dt>
          <dd className="account-summary-value">{balancesHidden ? hidden : `+${money(0)}`}</dd>
          <dd className="muted">{balancesHidden ? '••••' : '+0.0%'}</dd>
        </div>
        <div className="profile-card">
          <dt>Income / dividends</dt>
          <dd className="account-summary-value">{balancesHidden ? hidden : money(0)}</dd>
        </div>
      </dl>

      <div className="account-sections">
        <section aria-labelledby="pies-title">
          <h2 id="pies-title" className="account-section-title">
            Pies
          </h2>
          <div className="profile-card">
            <EmptyState
              title="No pies yet"
              description="A pie holds a 100%-allocated slice of this account across one or more tickers."
            />
          </div>
        </section>
        <section aria-labelledby="holdings-title">
          <h2 id="holdings-title" className="account-section-title">
            Holdings
          </h2>
          <div className="profile-card">
            <EmptyState
              title="No direct holdings"
              description="Holdings added straight to this account (not inside a pie) will show up here."
            />
          </div>
        </section>
      </div>

      <Drawer open={editing} title="Edit account" onClose={closeEditor}>
        <AccountForm
          account={account}
          submitLabel="Save changes"
          onSubmit={async (details) => {
            setAccount(await updateAccount(user.id, account.id, details));
            closeEditor();
          }}
        />
      </Drawer>

      <Drawer open={confirming} title="Delete account" onClose={closeConfirm}>
        <div className="drawer-form">
          <p>
            This will permanently delete <strong>{account.name}</strong>. This action cannot be
            undone.
          </p>
          {deleteError && (
            <p className="login-error" role="alert">
              {deleteError}
            </p>
          )}
          <div className="profile-actions">
            <button type="button" className="settings-delete" disabled={busy} onClick={remove}>
              Delete account
            </button>
            <button type="button" className="button-outline" onClick={closeConfirm}>
              Cancel
            </button>
          </div>
        </div>
      </Drawer>
    </section>
  );
}
