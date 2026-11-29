import './Dashboard.css';
import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { listAccounts } from '../../api/api.js';
import { Icon } from '../../icons/icons.jsx';
import { EmptyState } from '../../components/EmptyState/EmptyState.jsx';

function greeting(date = new Date()) {
  const hour = date.getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 18) return 'Good afternoon';
  return 'Good evening';
}

export function Dashboard({ user, balancesHidden = false }) {
  const navigate = useNavigate();
  const currency = user.currency || 'GBP';
  const money = (amount) =>
    new Intl.NumberFormat(undefined, { style: 'currency', currency, currencyDisplay: 'narrowSymbol' }).format(
      amount,
    );
  const [accounts, setAccounts] = useState([]);
  const [loadError, setLoadError] = useState('');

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

  const netWorth =balancesHidden ? '••••••' : '0.00';
  return (
    <>
      <section className="hero" aria-labelledby="dashboard-title">
        <h2 id="dashboard-title" className="eyebrow">
          Dashboard
        </h2>
        <h1 className="greeting">
          {greeting()}, {[user?.first_name, user?.last_name].filter(Boolean).join(' ') || user?.username}
        </h1>
        <p className="hero-figure">
          <span className="hero-currency">{currency}</span> {netWorth}
        </p>
        <p className="muted">Net worth across every account you&apos;re tracking.</p>
      </section>

      <div className="bento">
        <section className="bento-wide" aria-labelledby="accounts-title">
          <h2 id="accounts-title" className="section-title">
            <Link className="section-title-link" to="/accounts">
              Accounts
            </Link>
          </h2>
          {loadError && (
            <p className="login-error" role="alert">
              {loadError}
            </p>
          )}
          {accounts.length === 0 ? (
            <EmptyState
              title="No accounts yet"
              description="Create an account to start tracking pies and holdings against it."
              action="Create an account"
              onAction={() => navigate('/accounts', { state: { create: true } })}
            />
          ) : (
            <ul className="account-tiles">
              {accounts.map((account) => (
                <li key={account.id} className="account-tile">
                  <div className="account-tile-head">
                    <Icon name={account.icon} />
                    <Link className="account-card-link" to={`/accounts/${account.id}`}>
                      <strong>{account.name}</strong>
                    </Link>
                    <span className="chip">{account.account_type}</span>
                  </div>
                  <p className="account-tile-value">{balancesHidden ? '••••••' : money(0)}</p>
                  <p className="account-tile-change muted">
                    {balancesHidden ? '••••' : `+${money(0)} (+0.0%)`}
                  </p>
                  <p className="account-tile-counts muted">0 pies · 0 holdings</p>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section aria-labelledby="goals-title">
          <h2 id="goals-title" className="section-title">
            Goals
          </h2>
          <EmptyState
            title="No active goals"
            description="Set a goal and map accounts or pies to it to track progress toward it."
            action="Set a goal"
          />
        </section>
      </div>
    </>
  );
}
