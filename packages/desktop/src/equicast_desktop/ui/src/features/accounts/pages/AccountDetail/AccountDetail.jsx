import { SummaryStrip } from '../../../../shared/components/SummaryStrip/SummaryStrip.jsx';
import './AccountDetail.css';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { BsPlusLg } from 'react-icons/bs';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { profitClass } from '../../../../utils/profit.js';
import { createHolding, createPie, removeAccount } from '../../../../api/accounts/index.js';
import { EditAccountModal } from '../../components/EditAccountModal/EditAccountModal.jsx';
import { Icon } from '../../../../icons/Icon.jsx';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { HoldingSearch } from '../../../../shared/components/HoldingSearch/HoldingSearch.jsx';
import { HoldingCard } from '../../../../shared/components/HoldingCard/HoldingCard.jsx';
import { ImportSourcePicker } from '../../components/ImportSourceSelect/ImportSourceSelect.jsx';
import { DelistedNotice } from '../../components/DelistedNotice/DelistedNotice.jsx';
import { DetailSkeleton } from '../../components/DetailSkeleton/DetailSkeleton.jsx';
import { LazySection } from '../../components/LazySection/LazySection.jsx';
import { AccountAllocations } from '../../components/AccountAllocations/AccountAllocations.jsx';
import { AccountCompactHeader } from '../../components/AccountCompactHeader/AccountCompactHeader.jsx';
import { useRiskChip } from '../../hooks/useRiskChip.jsx';
import { AccountHeading } from '../../components/AccountHeading/AccountHeading.jsx';
import { AccountHighlights } from '../../components/AccountHighlights/AccountHighlights.jsx';
import { AccountValueChart } from '../../components/AccountValueChart/AccountValueChart.jsx';
import { useAccountSummary } from '../../hooks/useAccountSummary.js';
import { useInstrumentDetails } from '../../hooks/useInstrumentDetails.js';
import { accountSummaryItems, combineHoldings } from '../../utils/accountSummary.js';
import { useImportFile } from '../../hooks/useImportFile.js';
import { ImportProgress } from '../../../../shared/components/ImportProgress/ImportProgress.jsx';
import { useAccountLoad } from '../../hooks/useAccountLoad.js';
import { useAccountDerived, useInstrumentLabels } from '../../hooks/useAccountDerived.js';
import { accountDataKey } from '../../utils/accountDataKey.js';
import { PieForm } from '../../components/PieForm/PieForm.jsx';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { AccountTransactions } from '../../components/AccountTransactions/AccountTransactions.jsx';
import { SortMenu } from '../../../../shared/components/SortMenu/SortMenu.jsx';
import {
  awaitsPrice,
  chooseHoldingSort,
  HOLDING_SORT_OPTIONS,
  loadHoldingSort,
  PIE_SORT_STORAGE_KEY,
  saveHoldingSort,
} from '../../utils/sortHoldings.js';

/**
 * @typedef {{ id: number, name: string, description: string, icon: string, account_type: string, vendor: string,
 *   value: number, cost: number, profit: number, profit_pct: number }} Account
 * @typedef {{ id: number, name: string, description: string, icon: string, value: number,
 *   profit: number, profit_pct: number, holdings: PiePosition[] }} Pie
 * @typedef {{ id: number, ticker: string, name: string, instrument_type: string, icon_url: string,
 *   quantity: number, average_price: number, price: number | null, value: number,
 *   profit: number, profit_pct: number, currency?: string }} Holding
 * @typedef {{ symbol: string, quantity: number, value: number, profit: number,
 *   profit_pct: number }} PiePosition
 */

/**
 * One investment account: its totals, its pies and holdings, and where to edit or delete it.
 *
 * @param {object} props
 * @param {{ id: number, currency?: string, live_refresh_minutes?: number, risk_view?: string }} props.user
 * @param {boolean} [props.balancesHidden]
 */
export function AccountDetail({ user, balancesHidden = false }) {
  const accountId = Number(useParams().accountId);
  const navigate = useNavigate();
  /** @param {number} amount */
  const money = (amount) =>
    new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency: user.currency || 'GBP',
      currencyDisplay: 'narrowSymbol',
    }).format(amount);
  const [editing, setEditing] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [deleteError, setDeleteError] = useState('');
  const [busy, setBusy] = useState(false);
  const [addingHolding, setAddingHolding] = useState(false);
  const [holdingSort, setHoldingSort] = useState(loadHoldingSort);
  const [pieSort, setPieSort] = useState(() => loadHoldingSort(PIE_SORT_STORAGE_KEY));
  /** @param {string} key */
  const chooseSort = (key) => {
    const next = chooseHoldingSort(holdingSort, key);
    setHoldingSort(next);
    saveHoldingSort(next);
  };
  /** @param {string} key */
  const choosePieSort = (key) => {
    const next = chooseHoldingSort(pieSort, key);
    setPieSort(next);
    saveHoldingSort(next, PIE_SORT_STORAGE_KEY);
  };
  const importFile = useImportFile();
  const [version, setVersion] = useState(0);
  const { account, holdings, pies, loadError, tick, setAccount, setHoldings, setPies } =
    useAccountLoad(accountId, user.id, version, user.live_refresh_minutes ?? 5);
  const summary = useAccountSummary(accountId, tick);
  const dataKey = useMemo(
    () => accountDataKey(account, holdings, pies, version),
    [account, holdings, pies, version],
  );
  const [addingPie, setAddingPie] = useState(false);
  const combined = useMemo(() => combineHoldings(holdings, pies), [holdings, pies]);
  const chip = useRiskChip(accountId, undefined, dataKey, combined, user.risk_view);
  const { lookups, stats, sortedPies, sortedHoldings } = useAccountDerived(
    combined,
    holdings,
    pies,
    { holdings: holdingSort, pies: pieSort },
  );
  // Only names and icons are shown here, so the slower currency lookup per ticker is left out.
  const details = useInstrumentDetails(lookups, { figures: false });
  const instruments = useInstrumentLabels(details, holdings);
  const [compact, setCompact] = useState(false);
  const headingRef = useRef(/** @type {HTMLDivElement | null} */ (null));
  const closeEditor = useCallback(() => setEditing(false), []);
  const closePieForm = useCallback(() => setAddingPie(false), []);
  const closeHoldingForm = useCallback(() => setAddingHolding(false), []);
  const closeConfirm = useCallback(() => {
    setConfirming(false);
    setDeleteError('');
  }, []);

  // Show the compact header once the page heading has scrolled out of view.
  const loaded = account !== null;
  useEffect(() => {
    const node = headingRef.current;
    if (!node) return undefined;
    const observer = new IntersectionObserver(([entry]) => setCompact(!entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, [loaded]);

  async function remove() {
    if (!account) return;
    setDeleteError('');
    setBusy(true);
    try {
      await removeAccount(account.id);
      navigate('/accounts', { replace: true });
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : String(err));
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
  if (!account) return <DetailSkeleton label="Loading account…" />;

  const hidden = '••••••';
  const currency = user.currency || 'GBP';
  /** @param {number} profit @param {number} percent */
  const profitText = (profit, percent) => {
    const sign = profit < 0 ? '-' : '+';
    return `${sign}${money(Math.abs(profit))} (${sign}${Math.abs(percent).toFixed(1)}%)`;
  };
  // With nothing held there is no history, growth or trade to show.
  const invested = combined.length > 0;
  return (
    <section className="profile profile-reveal" aria-labelledby="account-title">
      {compact && (
        <AccountCompactHeader account={account} hidden={balancesHidden} money={money} risk={chip} />
      )}
      <AccountHeading
        headingRef={headingRef}
        account={account}
        risk={chip}
        summary={summary}
        hidden={balancesHidden}
        money={money}
        importing={importFile.busy}
        onImport={() => importFile.start(account)}
        onDelete={() => setConfirming(true)}
        onEdit={() => setEditing(true)}
      />

      <SummaryStrip
        compact
        items={accountSummaryItems(account, stats, summary, currency, balancesHidden)}
      />
      <AccountHighlights
        stats={stats}
        profit={account.profit}
        realised={summary?.realised ?? null}
        hidden={balancesHidden}
        money={money}
      />

      <DelistedNotice />

      {combined.some((item) => item.quantity > 0) && (
        <AccountValueChart user={user} accountId={account.id} accountName={account.name} />
      )}

      <div className="account-sections">
        <section aria-labelledby="pies-title">
          <div className="account-section-heading">
            <h2 id="pies-title" className="account-section-title">
              Pies
            </h2>
            <div className="account-section-actions">
              <SortMenu
                label="Sort pies"
                options={HOLDING_SORT_OPTIONS}
                sort={pieSort}
                onSelect={choosePieSort}
              />
              <button
                type="button"
                className="button-outline account-add"
                aria-label="Add Pie"
                title="Add Pie"
                onClick={() => setAddingPie(true)}
              >
                <BsPlusLg aria-hidden="true" />
              </button>
            </div>
          </div>
          {pies.length === 0 ? (
            <div className="profile-card">
              <EmptyState
                title="No pies yet"
                description="A pie holds a 100%-allocated slice of this account across one or more tickers."
              />
            </div>
          ) : (
            <ul className="holding-list">
              {sortedPies.map((pie) => (
                <li
                  key={pie.id}
                  className="profile-card holding-item holding-position"
                  title={pie.description || undefined}
                >
                  <span className="holding-main">
                    <span className="instrument-name">
                      <Icon name={pie.icon} />
                      <Link className="holding-link" to={`/accounts/${account.id}/pies/${pie.id}`}>
                        <strong>{pie.name}</strong>
                      </Link>
                    </span>
                    <span className="muted">
                      {pie.holdings.length === 1 ? '1 holding' : `${pie.holdings.length} holdings`}
                    </span>
                  </span>
                  <span className="holding-figures">
                    <strong>{balancesHidden ? hidden : money(pie.value)}</strong>
                    <span className={profitClass(pie.profit, 'muted')}>
                      {balancesHidden
                        ? '••••'
                        : pie.holdings.some(awaitsPrice)
                          ? 'Loading…'
                          : profitText(pie.profit, pie.profit_pct)}
                    </span>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
        <section aria-labelledby="holdings-title">
          <div className="account-section-heading">
            <h2 id="holdings-title" className="account-section-title">
              Holdings
            </h2>
            <div className="account-section-actions">
              <SortMenu
                label="Sort holdings"
                options={HOLDING_SORT_OPTIONS}
                sort={holdingSort}
                onSelect={chooseSort}
              />
              <button
                type="button"
                className="button-outline account-add"
                aria-label="Add Holding"
                title="Add Holding"
                onClick={() => setAddingHolding(true)}
              >
                <BsPlusLg aria-hidden="true" />
              </button>
            </div>
          </div>
          {holdings.length === 0 ? (
            <div className="profile-card">
              <EmptyState
                title="No direct holdings"
                description="Holdings added straight to this account (not inside a pie) will show up here."
              />
            </div>
          ) : (
            <ul className="holding-list">
              {sortedHoldings.map((holding) => {
                // Until its live price arrives, a holding is valued at what it cost.
                const { value, profit, profit_pct: percent } = holding;
                return (
                  <HoldingCard
                    key={holding.id}
                    ticker={holding.ticker}
                    name={holding.name}
                    instrumentType={holding.instrument_type}
                    iconUrl={holding.icon_url}
                    quantity={holding.quantity}
                    delisted={holding.delisted}
                    value={balancesHidden ? hidden : money(value)}
                  >
                    <span className={profitClass(holding.price == null ? 0 : profit, 'muted')}>
                      {balancesHidden
                        ? '••••'
                        : holding.price == null
                          ? holding.delisted || holding.noPrice
                            ? '—'
                            : 'Loading…'
                          : profitText(profit, percent)}
                    </span>
                  </HoldingCard>
                );
              })}
            </ul>
          )}
        </section>
      </div>

      {invested && (
        <>
          <LazySection key={`allocations-${account.id}`} size="tall">
            <AccountAllocations
              accountId={account.id}
              refreshKey={dataKey}
              holdings={combined}
              instruments={instruments}
              money={money}
            />
          </LazySection>
          <LazySection key={`transactions-${account.id}`} size="medium">
            <AccountTransactions
              accountId={account.id}
              combined={combined}
              holdings={holdings}
              pies={pies}
              currency={currency}
              balancesHidden={balancesHidden}
              onChanged={() => setVersion((was) => was + 1)}
            />
          </LazySection>
        </>
      )}

      <EditAccountModal
        open={editing}
        account={account}
        onClose={closeEditor}
        onSaved={setAccount}
      />

      <input {...importFile.inputProps} />
      <ImportSourcePicker {...importFile.pickerProps} />
      <ImportProgress {...importFile.progressProps} />
      <Spotlight open={addingPie} label="Add pie" onClose={closePieForm}>
        <div className="spotlight-confirm">
          <h2>Add pie</h2>
          <PieForm
            submitLabel="Add pie"
            onSubmit={async (details) => {
              const pie = await createPie(account.id, details);
              setPies((current) => [
                ...current,
                { holdings: [], value: 0, profit: 0, profit_pct: 0, ...pie },
              ]);
              closePieForm();
            }}
          />
        </div>
      </Spotlight>

      <Spotlight open={addingHolding} label="Add holding" onClose={closeHoldingForm}>
        <HoldingSearch
          onSelect={async (item) => {
            const holding = await createHolding(account.id, {
              ticker: item.symbol,
              name: item.name,
              exchange: item.exchange,
              instrument_type: item.instrument_type,
              website: item.website,
            });
            setHoldings((current) => [...current, holding]);
            closeHoldingForm();
          }}
        />
      </Spotlight>

      <Spotlight open={confirming} label="Delete account" onClose={closeConfirm}>
        <div className="spotlight-confirm">
          <h2>Delete account</h2>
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
            <button type="button" className="button-outline" data-autofocus onClick={closeConfirm}>
              Cancel
            </button>
          </div>
        </div>
      </Spotlight>
    </section>
  );
}
