import './Dashboard.css';
import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import config from '../../../../config/config.js';
import { listAccounts, listAccountsWithToday } from '../../../../api/accounts/index.js';
import { Icon } from '../../../../icons/Icon.jsx';
import { CompactBar } from '../../../../shared/components/CompactBar/CompactBar.jsx';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { Logo } from '../../../../shared/components/Logo/Logo.jsx';
import { AccountTilesSkeleton } from '../../components/AccountTilesSkeleton/AccountTilesSkeleton.jsx';
import { changeText, moneyFormat } from '../../../../utils/format.js';
import { profitClass } from '../../../../utils/profit.js';
import { greeting } from '../../../../utils/time.js';
import { DashboardGoals } from '../../components/DashboardGoals/DashboardGoals.jsx';
import { useAccountCount } from '../../hooks/useAccountCount.js';
import { PinnedWatchlist } from '../../components/PinnedWatchlist/PinnedWatchlist.jsx';
import { SectionHeading } from '../../components/SectionHeading/SectionHeading.jsx';
import { topAccounts } from '../../utils/sortAccounts.js';

/**
 * @typedef {{ id: number, name: string, icon: string, account_type: string, value: number,
 *   cost?: number, profit: number, profit_pct: number, holdings_count: number, pies_count: number,
 *   today_change?: number | null }} Account
 * @typedef {{ id: number, currency?: string, first_name?: string, last_name?: string, username?: string,
 *   live_refresh_minutes?: number, dashboard_accounts_sort?: string,
 *   dashboard_goals_sort?: string }} User
 */

const { defaultCurrency, mask, shortMask } = config.format;
const { accounts: accountsRoute } = config.dock.routes;

/** @param {{ user: User, balancesHidden?: boolean }} props */
export function Dashboard({ user, balancesHidden = false }) {
  const navigate = useNavigate();
  const currency = user.currency || defaultCurrency;
  const money = moneyFormat(currency);
  const [accounts, setAccounts] = useState(/** @type {Account[]} */ ([]));
  const [loadError, setLoadError] = useState('');
  const [loaded, setLoaded] = useState(false);
  const headingRef = useRef(null);
  const sort = user.dashboard_accounts_sort ?? config.dashboard.defaultAccountSort;
  const count = useAccountCount();
  const change = (/** @type {number} */ profit, /** @type {number} */ percent) => {
    return changeText(money, profit, percent);
  };

  useEffect(() => {
    let current = true;
    (sort === 'day_change' ? listAccountsWithToday : listAccounts)()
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
  }, [sort]);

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
        <section className="bento-wide bento-accounts" aria-labelledby="accounts-title">
          <SectionHeading
            id="accounts-title"
            title="Accounts"
            to={accountsRoute}
            seeAll={
              accounts.length > 0 ? { to: accountsRoute, label: 'See all accounts' } : undefined
            }
            addLabel="New account"
            onAdd={accounts.length > 0 ? createAccount : undefined}
          />
          {loadError && (
            <p className="login-error" role="alert">
              {loadError}
            </p>
          )}
          {!loaded ? (
            <AccountTilesSkeleton count={count} />
          ) : accounts.length === 0 ? (
            <EmptyState
              title="No accounts yet"
              description="Create an account to start tracking pies and holdings against it."
              action="Create an account"
              onAction={createAccount}
            />
          ) : (
            <ul className="account-tiles">
              {topAccounts(accounts, sort, count).map((account) => (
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

        <DashboardGoals
          refreshMinutes={user.live_refresh_minutes}
          hidden={balancesHidden}
          sort={user.dashboard_goals_sort ?? config.dashboard.defaultGoalSort}
        />

        <PinnedWatchlist refreshMinutes={user.live_refresh_minutes} />
      </div>
    </>
  );
}
