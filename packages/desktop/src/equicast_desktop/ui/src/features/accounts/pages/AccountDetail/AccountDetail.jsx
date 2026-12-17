import './AccountDetail.css';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { moneyFormat } from '../../../../utils/format.js';
import { createHolding, createPie, removeAccount } from '../../../../api/accounts/index.js';
import { EditAccountModal } from '../../components/EditAccountModal/EditAccountModal.jsx';
import { HoldingSearch } from '../../../../shared/components/HoldingSearch/HoldingSearch.jsx';
import { AccountPies } from '../../components/AccountPies/AccountPies.jsx';
import { AccountHoldings } from '../../components/AccountHoldings/AccountHoldings.jsx';
import { ImportSourcePicker } from '../../components/ImportSourceSelect/ImportSourceSelect.jsx';
import { DelistedNotice } from '../../components/DelistedNotice/DelistedNotice.jsx';
import { DetailSkeleton } from '../../components/DetailSkeleton/DetailSkeleton.jsx';
import { LazySection } from '../../components/LazySection/LazySection.jsx';
import { AccountAllocations } from '../../components/AccountAllocations/AccountAllocations.jsx';
import { AccountCompactHeader } from '../../components/AccountCompactHeader/AccountCompactHeader.jsx';
import { useAccountMetrics } from '../../hooks/useAccountMetrics.js';
import { useChartSettled } from '../../../../hooks/useChartSettled.js';
import { useRiskChip } from '../../hooks/useRiskChip.jsx';
import { AccountHeading } from '../../components/AccountHeading/AccountHeading.jsx';
import { AccountFigures } from '../../components/AccountFigures/AccountFigures.jsx';
import { AccountSectionsSkeleton } from '../../components/AccountSectionsSkeleton/AccountSectionsSkeleton.jsx';
import { useAccountInfo } from '../../hooks/useAccountInfo.js';
import { useAccountToday } from '../../hooks/useAccountToday.js';
import { useInstrumentDetails } from '../../hooks/useInstrumentDetails.js';
import { combineHoldings } from '../../utils/accountSummary.js';
import { useImportFile } from '../../hooks/useImportFile.js';
import { ImportProgress } from '../../../../shared/components/ImportProgress/ImportProgress.jsx';
import { useAccountLoad } from '../../hooks/useAccountLoad.js';
import { useAccountDerived, useInstrumentLabels } from '../../hooks/useAccountDerived.js';
import { accountDataKey } from '../../utils/accountDataKey.js';
import { PieForm } from '../../components/PieForm/PieForm.jsx';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { AccountTransactions } from '../../components/AccountTransactions/AccountTransactions.jsx';
import {
  chooseHoldingSort,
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
  const money = moneyFormat(user.currency || 'GBP');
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
  const { account, holdings, pies, loadError, tick, setHoldings, setPies } = useAccountLoad(
    accountId,
    user.id,
    version,
    user.live_refresh_minutes ?? 5,
  );
  const { info, error: infoError, setInfo } = useAccountInfo(accountId);
  const today = useAccountToday(accountId, tick);
  const dataKey = useMemo(
    () => accountDataKey(account, holdings, pies, version),
    [account, holdings, pies, version],
  );
  const [addingPie, setAddingPie] = useState(false);
  const combined = useMemo(() => combineHoldings(holdings, pies), [holdings, pies]);
  // The risk reads the same market data as the chart, so it starts once the chart's history has
  // answered (or failed), without waiting for prices that may never arrive.
  const metrics = useAccountMetrics(accountId, version);
  const [chartSettled, onChartSettled] = useChartSettled(accountId, version);
  const chip = useRiskChip(
    accountId,
    undefined,
    chartSettled ? dataKey : null,
    combined,
    user.risk_view,
  );
  const { lookups, sortedPies, sortedHoldings } = useAccountDerived(combined, holdings, pies, {
    holdings: holdingSort,
    pies: pieSort,
  });
  // Only names and icons are shown here, so the slower currency lookup per ticker is left out.
  const details = useInstrumentDetails(lookups, { figures: false });
  const instruments = useInstrumentLabels(details, holdings, accountId);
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
  const loaded = info !== null;
  useEffect(() => {
    const node = headingRef.current;
    if (!node) return undefined;
    const observer = new IntersectionObserver(([entry]) => setCompact(!entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, [loaded]);

  async function remove() {
    if (!info) return;
    setDeleteError('');
    setBusy(true);
    try {
      await removeAccount(accountId);
      navigate('/accounts', { replace: true });
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : String(err));
      setBusy(false);
    }
  }

  if (infoError) {
    return (
      <section className="profile">
        <p className="login-error" role="alert">
          {infoError}
        </p>
        <Link to="/accounts">Back to accounts</Link>
      </section>
    );
  }
  if (!info) return <DetailSkeleton label="Loading account…" />;

  const currency = user.currency || 'GBP';
  // With nothing held there is no history, growth or trade to show.
  const invested = combined.length > 0;
  return (
    <section className="profile profile-reveal" aria-labelledby="account-title">
      {compact && (
        <AccountCompactHeader
          account={info}
          metrics={metrics}
          hidden={balancesHidden}
          money={money}
          risk={chip}
        />
      )}
      <AccountHeading
        headingRef={headingRef}
        account={info}
        risk={chip}
        summary={today}
        hidden={balancesHidden}
        money={money}
        importing={importFile.busy}
        onImport={() => importFile.start(info)}
        onDelete={() => setConfirming(true)}
        onEdit={() => setEditing(true)}
      />

      <AccountFigures
        key={version}
        user={user}
        accountId={accountId}
        name={info.name}
        metrics={metrics}
        today={today}
        showChart={Boolean(info.has_transactions) || combined.some((item) => item.quantity > 0)}
        loadingChart={!account && !loadError}
        hidden={balancesHidden}
        money={money}
        onChartSettled={onChartSettled}
      />

      <DelistedNotice />

      {loadError && (
        <p className="login-error" role="alert">
          {loadError}
        </p>
      )}
      {!account && !loadError && <AccountSectionsSkeleton />}
      {account && (
        <div className="account-sections">
          <AccountPies
            accountId={accountId}
            pies={pies}
            sorted={sortedPies}
            sort={pieSort}
            onSort={choosePieSort}
            onAdd={() => setAddingPie(true)}
            money={money}
            balancesHidden={balancesHidden}
          />
          <AccountHoldings
            holdings={holdings}
            sorted={sortedHoldings}
            sort={holdingSort}
            onSort={chooseSort}
            onAdd={() => setAddingHolding(true)}
            instruments={instruments}
            money={money}
            balancesHidden={balancesHidden}
          />
        </div>
      )}

      {invested && (
        <>
          <LazySection key={`allocations-${accountId}`} size="tall">
            <AccountAllocations
              accountId={accountId}
              refreshKey={dataKey}
              holdings={combined}
              instruments={instruments}
              money={money}
              heatmapReady={chartSettled}
            />
          </LazySection>
          <LazySection key={`transactions-${accountId}`} size="medium">
            <AccountTransactions
              accountId={accountId}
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

      <EditAccountModal open={editing} account={info} onClose={closeEditor} onSaved={setInfo} />

      <input {...importFile.inputProps} />
      <ImportSourcePicker {...importFile.pickerProps} />
      <ImportProgress {...importFile.progressProps} />
      <Spotlight open={addingPie} label="Add pie" onClose={closePieForm}>
        <div className="spotlight-confirm">
          <h2>Add pie</h2>
          <PieForm
            submitLabel="Add pie"
            onSubmit={async (details) => {
              const pie = await createPie(accountId, details);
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
            const holding = await createHolding(accountId, {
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
            This will permanently delete <strong>{info.name}</strong>. This action cannot be undone.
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
