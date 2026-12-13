import './Dashboard.css';
import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import config from '../../../../config/config.json';
import { listAccounts } from '../../../../api/accounts/index.js';
import { Icon } from '../../../../icons/Icon.jsx';
import { CompactBar } from '../../../../shared/components/CompactBar/CompactBar.jsx';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { Logo } from '../../../../shared/components/Logo/Logo.jsx';
import { PageLoading } from '../../../../shared/components/PageLoading/PageLoading.jsx';
import { profitClass } from '../../../../utils/profit.js';
import { greeting } from '../../../../utils/time.js';
import { DashboardGoals } from '../../components/DashboardGoals/DashboardGoals.jsx';
import { PinnedWatchlist } from '../../components/PinnedWatchlist/PinnedWatchlist.jsx';
import { SectionHeading } from '../../components/SectionHeading/SectionHeading.jsx';

/**
 * @typedef {{ id: number, name: string, icon: string, account_type: string, value: number,
 *   profit: number, profit_pct: number, holdings_count: number, pies_count: number }} Account
 * @typedef {{ id: number, currency?: string, first_name?: string, last_name?: string, username?: string,
 *   live_refresh_minutes?: number }} User
 */

const { defaultCurrency, mask, shortMask } = config.format;
const currencyDisplay = /** @type {'narrowSymbol'} */ (config.format.currencyDisplay);
const { accounts: accountsRoute } = config.dock.routes;

/** @param {{ user: User, balancesHidden?: boolean }} props */
export function Dashboard({ user, balancesHidden = false }) {
  const navigate = useNavigate();
  const currency = user.currency || defaultCurrency;
  const money = (/** @type {number} */ amount) =>
    new Intl.NumberFormat(undefined, { style: 'currency', currency, currencyDisplay }).format(
      amount,
    );
  const [accounts, setAccounts] = useState(/** @type {Account[]} */ ([]));
  const [loadError, setLoadError] = useState('');
  const [loaded, setLoaded] = useState(false);
  const headingRef = useRef(null);
  const change = (/** @type {number} */ profit, /** @type {number} */ percent) => {
    const sign = profit < 0 ? '-' : '+';
    return `${sign}${money(Math.abs(profit))} (${sign}${Math.abs(percent).toFixed(1)}%)`;
  };

  useEffect(() => {
    let current = true;
    listAccounts()
      .then((items) => {
        if (current) setAccounts(items);
      })
      .catch((err) => {
        if (current) setLoadError(err.message);
      })
      .finally(() => {
        if (current) setLoaded(true);
      });
    return () => {
      current = false;
    };
  }, []);

  const createAccount = () => navigate(accountsRoute, { state: { create: true } });

  const total = accounts.reduce((sum, account) => sum + account.value, 0);
  const profit = accounts.reduce((sum, account) => sum + account.profit, 0);
  const netWorth = balancesHidden
    ? mask
    : new Intl.NumberFormat(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }).format(total);
  const totalChange = change(profit, total === profit ? 0 : (profit / (total - profit)) * 100);

  return (
    <>
      <CompactBar headingRef={headingRef} name={<Logo size={config.logo.compactSize} />}>
        {loaded && !loadError && (
          <>
            <strong>
              {currency} {netWorth}
            </strong>{' '}
            {accounts.length > 0 && (
              <span className={profitClass(profit, 'muted')}>
                {balancesHidden ? shortMask : totalChange}
              </span>
            )}
          </>
        )}
      </CompactBar>
      <section ref={headingRef} className="hero" aria-labelledby="dashboard-title">
        <div className="hero-brand">
          <Logo />
        </div>
        <h2 id="dashboard-title" className="eyebrow">
          Dashboard
        </h2>
        <h1 className="greeting">
          {greeting()},{' '}
          {[user?.first_name, user?.last_name].filter(Boolean).join(' ') || user?.username}
        </h1>
        <p className="hero-figure">
          <span className="hero-currency">{currency}</span> {netWorth}
        </p>
        <p className="muted">Net worth across every account you&apos;re tracking.</p>
      </section>

      <div className="bento">
        <section className="bento-wide" aria-labelledby="accounts-title">
          <SectionHeading
            id="accounts-title"
            title="Accounts"
            to={accountsRoute}
            seeAll={
              accounts.length > 0 ? { to: accountsRoute, label: 'See all accounts' } : undefined
            }
            addLabel="New account"
            onAdd={createAccount}
          />
          {loadError && (
            <p className="login-error" role="alert">
              {loadError}
            </p>
          )}
          {!loaded ? (
            <PageLoading label="Loading accounts…" />
          ) : accounts.length === 0 ? (
            <EmptyState
              title="No accounts yet"
              description="Create an account to start tracking pies and holdings against it."
              action="Create an account"
              onAction={createAccount}
            />
          ) : (
            <ul className="account-tiles">
              {accounts.map((account) => (
                <li key={account.id} className="account-tile">
                  <div className="account-tile-head">
                    <Icon name={account.icon} />
                    <Link className="account-card-link" to={`${accountsRoute}/${account.id}`}>
                      <strong>{account.name}</strong>
                    </Link>
                  </div>
                  <span className="chip">{account.account_type}</span>
                  <p className="account-tile-value">
                    {balancesHidden ? mask : money(account.value)}
                  </p>
                  <div className="account-tile-footer">
                    <p className="muted">
                      {account.pies_count} {account.pies_count === 1 ? 'pie' : 'pies'} ·{' '}
                      {account.holdings_count}{' '}
                      {account.holdings_count === 1 ? 'holding' : 'holdings'}
                    </p>
                    <p className={profitClass(account.profit, 'muted')}>
                      {balancesHidden ? shortMask : change(account.profit, account.profit_pct)}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <PinnedWatchlist refreshMinutes={user.live_refresh_minutes} />

        <DashboardGoals refreshMinutes={user.live_refresh_minutes} hidden={balancesHidden} />
      </div>
    </>
  );
}
