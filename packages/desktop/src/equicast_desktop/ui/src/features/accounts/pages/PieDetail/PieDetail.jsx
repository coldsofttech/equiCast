import { PieHeading } from '../../components/PieHeading/PieHeading.jsx';
import { usePieLoad } from '../../hooks/usePieLoad.js';
import { usePieInfo } from '../../hooks/usePieInfo.js';
import { usePieToday } from '../../hooks/usePieToday.js';
import { usePieMetrics } from '../../hooks/usePieMetrics.js';
import { usePieQuantities } from '../../hooks/usePieQuantities.js';
import { usePieInstruments } from '../../hooks/usePieInstruments.js';
import { useMoveInstruments } from '../../hooks/useMoveInstruments.js';

/** @type {{ symbol: string }[]} */
const NO_OPTIONS = [];
import { PieFigures } from '../../components/PieFigures/PieFigures.jsx';
import { PieCompactHeader } from '../../components/PieCompactHeader/PieCompactHeader.jsx';
import { pieStats } from '../../utils/pieSummary.js';
import { pieDataKey } from '../../utils/pieDataKey.js';
import '../AccountDetail/AccountDetail.css';
import './PieDetail.css';
import { useEffect, useRef, useState } from 'react';
import { useLocation, useParams } from 'react-router-dom';
import { moneyFormat } from '../../../../utils/format.js';
import {
  exportFromPie,
  importIntoPie,
  replacePieHoldings,
} from '../../../../api/accounts/index.js';
import { useChartSettled } from '../../../../hooks/useChartSettled.js';
import { useRiskChip } from '../../hooks/useRiskChip.jsx';
import { AllocationEditor } from '../../components/AllocationEditor/AllocationEditor.jsx';
import { DetailSkeleton } from '../../components/DetailSkeleton/DetailSkeleton.jsx';
import { PieLoadError } from '../../components/PieLoadError/PieLoadError.jsx';
import { CardRowSkeleton } from '../../components/CardRowSkeleton/CardRowSkeleton.jsx';
import { PieMoveDialog } from '../../components/PieMoveDialog/PieMoveDialog.jsx';
import { usePieMove } from '../../hooks/usePieMove.js';
import { SortMenu } from '../../../../shared/components/SortMenu/SortMenu.jsx';
import {
  chooseHoldingSort,
  HOLDING_SORT_OPTIONS,
  loadHoldingSort,
  saveHoldingSort,
} from '../../utils/sortHoldings.js';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { PieHoldingList } from '../../components/PieHoldingList/PieHoldingList.jsx';
import { PieActivity } from '../../components/PieActivity/PieActivity.jsx';
import { PieActions } from '../../components/PieActions/PieActions.jsx';
import { EditPieModal } from '../../components/EditPieModal/EditPieModal.jsx';

/**
 * @typedef {{ id: number, name: string, description: string, icon: string }} Pie
 * @typedef {{ symbol: string, target_pct: number, quantity: number, average_price: number,
 *   price: number | null, value: number | null, actual_pct: number | null,
 *   drift_pct: number | null, delisted?: boolean }} PieHolding
 */

/**
 * One pie: its holdings with each target allocation, actual weight and drift. Read-only.
 *
 * @param {object} props
 * @param {{ id: number, currency?: string, live_refresh_minutes?: number, default_period?: string, risk_view?: string }} props.user
 * @param {boolean} [props.balancesHidden]
 */
export function PieDetail({ user, balancesHidden = false }) {
  const params = useParams();
  const accountId = Number(params.accountId);
  const pieId = Number(params.pieId);
  const money = moneyFormat(user.currency || 'GBP');
  // The account page hands over the pie it was showing, so the page opens without waiting for it.
  const seeded = useLocation().state?.pie;
  const known = seeded?.id === pieId ? seeded : null;
  const [version, setVersion] = useState(0);
  const { info, error: infoError, setInfo } = usePieInfo(accountId, pieId);
  const pie = info ?? known;
  const accountName = info?.account_name ?? '';
  const { holdings, loaded, loadError, tick, setHoldings } = usePieLoad(
    accountId,
    pieId,
    version,
    user.live_refresh_minutes || 5,
  );
  const quantities = usePieQuantities(accountId, pieId, version);
  const today = usePieToday(accountId, pieId, tick, loaded);
  const metrics = usePieMetrics(accountId, pieId, version);
  const [compact, setCompact] = useState(false);
  const [holdingSort, setHoldingSort] = useState(loadHoldingSort);
  const headingRef = useRef(/** @type {HTMLDivElement | null} */ (null));
  const [editing, setEditing] = useState(false);
  const { instruments, held } = usePieInstruments(accountId, pieId, holdings, version);
  const [chartSettled, onChartSettled] = useChartSettled(`${accountId}/${pieId}`, version);
  const [renaming, setRenaming] = useState(false);
  const move = usePieMove(accountId, holdings);
  const moveInstruments = useMoveInstruments(
    accountId,
    move.mode === 'import' ? move.options : NO_OPTIONS,
    instruments,
  );

  // Start from a blank page when the route points at another pie.
  const loadKey = `${user.id}/${accountId}/${pieId}`;
  const [shownKey, setShownKey] = useState(loadKey);
  if (shownKey !== loadKey) {
    setShownKey(loadKey);
    setEditing(false);
    setRenaming(false);
    move.close();
  }

  // The risk reads the same market data as the chart, so it starts once the chart has answered;
  // a pie with nothing held shows no chart and has no risk to wait for.
  const hasChart =
    Boolean(info?.has_transactions) ||
    holdings.some((holding) => holding.quantity > 0) ||
    Boolean(quantities?.some((item) => item.quantity > 0));
  const dataKey = pieDataKey(holdings, loaded, version);
  const chip = useRiskChip(
    accountId,
    pieId,
    chartSettled || !hasChart ? dataKey : null,
    holdings,
    user.risk_view,
  );

  // Show the compact header once the page heading has scrolled out of view.
  useEffect(() => {
    const node = headingRef.current;
    if (!node) return undefined;
    const observer = new IntersectionObserver(([entry]) => setCompact(!entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, [pie]);

  /** @param {string} key */
  const chooseSort = (key) => {
    const next = chooseHoldingSort(holdingSort, key);
    setHoldingSort(next);
    saveHoldingSort(next);
  };

  if (infoError) return <PieLoadError message={infoError} accountId={accountId} />;
  if (!pie) return <DetailSkeleton label="Loading pie…" sections={1} />;

  const stats = pieStats(holdings);
  const figures = metrics.data;
  const currency = user.currency || 'GBP';
  return (
    <section className="profile profile-reveal" aria-labelledby="pie-title">
      {compact && (
        <PieCompactHeader
          pie={pie}
          accountName={accountName}
          metrics={metrics}
          hidden={balancesHidden}
          money={money}
          risk={chip}
        />
      )}
      <PieHeading
        headingRef={headingRef}
        pie={pie}
        accountName={accountName}
        risk={chip}
        count={figures?.holdings_count ?? stats.count}
        summary={today}
        hidden={balancesHidden}
        money={money}
        actions={
          !editing && (
            <PieActions
              onImport={() => move.open('import')}
              onExport={() => move.open('export')}
              onEditAllocations={() => setEditing(true)}
              onEditPie={() => setRenaming(true)}
            />
          )
        }
      />

      <PieFigures
        key={version}
        user={user}
        accountId={accountId}
        pieId={pieId}
        name={pie.name}
        metrics={metrics}
        today={today}
        showChart={hasChart && !editing}
        loadingChart={!loaded && quantities === null && !info && !loadError}
        hidden={balancesHidden}
        money={money}
        onChartSettled={onChartSettled}
      />

      {loadError && (
        <p className="login-error" role="alert">
          {loadError}
        </p>
      )}

      <section aria-labelledby="pie-holdings-title">
        <div className="account-section-heading">
          <h2 id="pie-holdings-title" className="account-section-title">
            Holdings
          </h2>
          {!editing && holdings.length > 1 && (
            <div className="account-section-actions">
              <SortMenu
                label="Sort holdings"
                options={HOLDING_SORT_OPTIONS}
                sort={holdingSort}
                onSelect={chooseSort}
              />
            </div>
          )}
        </div>
        {editing ? (
          <AllocationEditor
            holdings={holdings}
            instruments={instruments}
            onCancel={() => setEditing(false)}
            onSave={async (allocations) => {
              setHoldings(await replacePieHoldings(accountId, pieId, allocations));
              setEditing(false);
            }}
          />
        ) : !loaded ? (
          loadError ? null : (
            <ul
              className="holding-list"
              role="status"
              aria-busy="true"
              aria-label="Loading holdings"
            >
              {Array.from({ length: Math.min(quantities?.length || 3, 6) }, (_, row) => (
                <CardRowSkeleton key={row} />
              ))}
            </ul>
          )
        ) : holdings.length === 0 ? (
          <div className="profile-card">
            <EmptyState
              title="No holdings yet"
              description="Holdings in this pie, with their target allocation, will show up here."
            />
          </div>
        ) : (
          <PieHoldingList
            holdings={holdings}
            instruments={instruments}
            sort={holdingSort}
            money={money}
            balancesHidden={balancesHidden}
          />
        )}
      </section>

      <PieActivity
        accountId={accountId}
        pieId={pieId}
        holdings={holdings}
        instruments={instruments}
        held={held}
        dataKey={dataKey}
        heatmapReady={chartSettled || !hasChart}
        money={money}
        currency={currency}
        balancesHidden={balancesHidden}
        onChanged={() => setVersion((was) => was + 1)}
      />

      <EditPieModal
        open={renaming}
        accountId={accountId}
        pie={pie}
        onClose={() => setRenaming(false)}
        onSaved={setInfo}
      />

      <PieMoveDialog
        mode={move.mode}
        options={move.options}
        loading={move.loading}
        error={move.error}
        instruments={moveInstruments}
        onClose={move.close}
        onSubmit={async (moved) => {
          const run = move.mode === 'import' ? importIntoPie : exportFromPie;
          setHoldings(await run(accountId, pieId, moved));
          setVersion((was) => was + 1);
          move.close();
        }}
      />
    </section>
  );
}
