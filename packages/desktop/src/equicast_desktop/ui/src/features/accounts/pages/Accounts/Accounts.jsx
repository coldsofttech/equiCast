import './Accounts.css';
import { useCallback, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { moneyFormat } from '../../../../utils/format.js';
import { createAccount } from '../../../../api/accounts/index.js';
import { AccountForm } from '../../components/AccountForm/AccountForm.jsx';
import { AccountsCompactHeader } from '../../components/AccountsCompactHeader/AccountsCompactHeader.jsx';
import { AccountsTable } from '../../components/AccountsTable/AccountsTable.jsx';
import { AccountListSkeleton } from '../../components/AccountListSkeleton/AccountListSkeleton.jsx';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { Pager } from '../../../../shared/components/Pager/Pager.jsx';
import { useAccountsPage } from '../../hooks/useAccountsPage.js';
import { useAccountsTotals } from '../../hooks/useAccountsTotals.js';
import { useScrolledPast } from '../../hooks/useScrolledPast.js';
import { useRefreshTick } from '../../../../hooks/useRefreshTick.js';

/**
 * The user's investment accounts. New ones are added from a spotlight dialog.
 *
 * @param {object} props
 * @param {{ id: number, currency?: string, live_refresh_minutes?: number }} props.user
 * @param {boolean} [props.balancesHidden]
 */
export function Accounts({ user, balancesHidden = false }) {
  const location = useLocation();
  const money = moneyFormat(user.currency || 'GBP');
  const [drawerOpen, setDrawerOpen] = useState(Boolean(location.state?.create));
  const closeDrawer = useCallback(() => setDrawerOpen(false), []);
  const [unpriced, setUnpriced] = useState(false);
  const tick = useRefreshTick(user.live_refresh_minutes ?? 5, unpriced);
  const list = useAccountsPage(tick);
  const totals = useAccountsTotals(tick + list.version);
  const [headingRef, compact] = useScrolledPast();
  const accounts = list.items;
  const loadError = list.error;
  const hasUnpriced = accounts.some((account) => account.unpriced_count > 0);
  if (hasUnpriced !== unpriced) setUnpriced(hasUnpriced);
  const pages = Math.max(1, Math.ceil(list.total / list.size));

  return (
    <section className="profile" aria-labelledby="accounts-page-title">
      {compact && <AccountsCompactHeader totals={totals} hidden={balancesHidden} money={money} />}
      <h2 id="accounts-page-title" className="eyebrow">
        Accounts
      </h2>
      <div className="page-heading" ref={headingRef}>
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
        {list.loading && accounts.length === 0 && !loadError ? (
          <AccountListSkeleton />
        ) : list.total === 0 && !list.loading && !loadError ? (
          <EmptyState
            title="No accounts yet"
            description="Create an account to start tracking pies and holdings against it."
          />
        ) : (
          <AccountsTable
            accounts={accounts}
            sorting={list.sorting}
            onSort={list.sortBy}
            hidden={balancesHidden}
            money={money}
          />
        )}
        {list.total > 0 && (
          <Pager
            page={list.page - 1}
            pages={pages}
            onPage={(next) => list.setPage(next + 1)}
            pageSize={list.size}
            onPageSize={list.changeSize}
          />
        )}
      </div>

      <Spotlight open={drawerOpen} label="Create account" onClose={closeDrawer}>
        <div className="spotlight-confirm">
          <h2>Create account</h2>
          <AccountForm
            submitLabel="Create account"
            onSubmit={async (details) => {
              await createAccount(details);
              list.reload();
              closeDrawer();
            }}
          />
        </div>
      </Spotlight>
    </section>
  );
}
