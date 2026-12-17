import './ImportReview.css';
import { useMemo, useState } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { ImportProgress } from '../../../../shared/components/ImportProgress/ImportProgress.jsx';
import { useCommitImport } from '../../hooks/useCommitImport.js';
import { useReviewActions } from '../../hooks/useReviewActions.js';
import { useImportEdits } from '../../hooks/useImportEdits.js';
import { useReviewRows } from '../../hooks/useReviewRows.js';
import '../../../screener/pages/Screener/Screener.css';
import '../../../screener/components/ScreenerResults/ScreenerTable.css';
import { useOutOfView } from '../../../screener/hooks/useOutOfView.js';
import { ReviewHeading } from '../../components/ReviewHeading/ReviewHeading.jsx';
import { ReviewNotices } from '../../components/ReviewNotices/ReviewNotices.jsx';
import { ReviewFilters } from '../../components/ReviewFilters/ReviewFilters.jsx';
import { TradeSections } from '../../components/TradeSections/TradeSections.jsx';
import { ExtraSections } from '../../components/ExtraSections/ExtraSections.jsx';
import { ReadyTable } from '../../components/ReadyTable/ReadyTable.jsx';
import { ImportAccordion } from '../../components/ImportAccordion/ImportAccordion.jsx';

/**
 * @typedef {{ ticker: string, add_quantity: number, add_average_price: number, quantity: number,
 *   average_price: number, existing: boolean, currency?: string, fx_rate?: number,
 *   original_price?: number }} Position
 * @typedef {{ name: string, type: string, icon: string, currency: string }} Details
 * @typedef {{ row_number: number, ticker: string | null, reason: string }} InvalidRow
 * @typedef {{ row_number: number, trade_date: string, ticker: string, side: string,
 *   no_of_shares: number, price: number, currency: string | null, fx_rate?: number | null,
 *   fx_rate_date?: string | null, average_price?: number }} Trade
 * @typedef {{ source_ticker: string, isin: string | null, currency: string | null,
 *   symbol: string | null, match: string, candidates: string[], rows: number }} Instrument
 * @typedef {{ row_number: number, ticker: string, action: string }} CorporateAction
 */

/**
 * Full-width review of a parsed CSV import: positions that will be written and rows left out.
 *
 * @param {{ user: { id: number, currency?: string } }} props
 */
export function ImportReview({ user }) {
  const { state } = useLocation();
  const navigate = useNavigate();
  /** @typedef {{ import_id: string, source?: string, kind?: string,
   *   positions: Position[], trades?: Trade[], duplicates?: Trade[], invalid_rows: InvalidRow[],
   *   instruments?: Instrument[], skipped?: Record<string, number>,
   *   corporate_actions?: CorporateAction[], notes?: string[],
   *   already_imported?: string[] }} Preview */
  const first = /** @type {Preview | undefined} */ (state?.preview);
  const [chosen, setChosen] = useState(
    () => new Set((first?.positions ?? []).map((item) => item.ticker)),
  );
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [selection, setSelection] = useState('all');
  const [sort, setSort] = useState({ key: 'ticker', ascending: true });
  const [errorSort, setErrorSort] = useState({ key: 'row', ascending: true });
  const [readyOpen, setReadyOpen] = useState(true);
  const [headingRef, scrolled] = useOutOfView();
  const [busy, setBusy] = useState(false);
  const { commit, progressProps } = useCommitImport(chosen.size, state?.fileName);
  const [error, setError] = useState('');
  const { preview, symbols, setSymbols, pieChoices, setPieChoices, edits, where, updating } =
    useImportEdits(first, setChosen, setError);
  const positions = useMemo(() => preview?.positions ?? [], [preview]);
  const invalid = useMemo(() => preview?.invalid_rows ?? [], [preview]);
  const trades = useMemo(() => preview?.trades ?? [], [preview]);
  const duplicates = useMemo(() => preview?.duplicates ?? [], [preview]);
  const isTrades = preview?.kind === 'trades';
  const showRates = positions.some((item) => item.original_price > 0);
  const instruments = useMemo(() => preview?.instruments ?? [], [preview]);
  const skipped = Object.entries(preview?.skipped ?? {});
  const corporateActions = preview?.corporate_actions ?? [];
  const notes = preview?.notes ?? [];
  const alreadyImported = preview?.already_imported ?? [];
  // A file of market symbols needs no mapping, so the table only appears when there is something
  // to check: a broker's tickers, or a symbol that was saved or chosen.
  const pies = preview?.pies ?? [];
  const mapped =
    preview?.source === 'trading212' ||
    pies.length > 0 ||
    instruments.some((i) => i.match !== 'ticker');
  const { visible, visibleInvalid, pager, details, showTrades, showDuplicates } = useReviewRows({
    positions,
    invalid,
    instruments,
    filters: { query, status, selection },
    chosen,
    sort,
    errorSort,
    readyOpen,
    busy,
  });

  const { toggle, toggleVisible, submit } = useReviewActions({
    chosen,
    setChosen,
    visible,
    total: positions.length,
    importId: preview?.import_id,
    edits,
    where,
    commit,
    setBusy,
    setError,
    done: (saved) =>
      // Replace the review in history so Back from the account does not return to a used import.
      navigate(`/accounts/${state.accountId}`, {
        replace: true,
        state: { delisted: saved?.delisted ?? [] },
      }),
  });

  if (!preview) return <Navigate to="/import" replace />;

  /** @param {string} key */
  const sortBy = (key) =>
    setSort((current) => ({ key, ascending: current.key === key ? !current.ascending : true }));
  /** @param {string} key */
  const sortErrorsBy = (key) =>
    setErrorSort((current) => ({
      key,
      ascending: current.key === key ? !current.ascending : true,
    }));

  const accountName = state?.accountName;
  const defaultCurrency = user.currency || 'GBP';

  return (
    <section className="profile" aria-labelledby="import-review-title">
      <ImportProgress {...progressProps} />
      <ReviewHeading
        accountName={accountName}
        isTrades={isTrades}
        scrolled={scrolled}
        headingRef={headingRef}
        count={chosen.size}
        disabled={busy || updating || chosen.size === 0}
        onImport={submit}
        error={error}
      />
      <ReviewNotices
        alreadyImported={alreadyImported}
        notes={notes}
        corporateActions={corporateActions}
      />

      <ReviewFilters
        query={query}
        onQuery={setQuery}
        status={status}
        onStatus={setStatus}
        selection={selection}
        onSelection={setSelection}
      />

      <ImportAccordion
        id="import-ready"
        title="Ready to import"
        count={positions.length}
        open={readyOpen}
        onToggle={() => setReadyOpen((open) => !open)}
      >
        {visible.length === 0 ? (
          <p className="muted">No positions match these filters.</p>
        ) : (
          <ReadyTable
            rows={visible}
            pager={pager}
            details={details}
            chosen={chosen}
            onToggle={toggle}
            onToggleAll={toggleVisible}
            sort={sort}
            onSort={sortBy}
            showRates={showRates}
            currency={defaultCurrency}
          />
        )}
      </ImportAccordion>

      <TradeSections
        isTrades={isTrades}
        trades={trades}
        duplicates={duplicates}
        details={details}
        currency={defaultCurrency}
        onShowTrades={showTrades}
        onShowDuplicates={showDuplicates}
      />
      <ExtraSections
        instruments={mapped ? instruments : []}
        symbols={symbols}
        onSymbol={(ticker, symbol) => setSymbols((known) => ({ ...known, [ticker]: symbol }))}
        pies={pies}
        destinations={pieChoices}
        onDestination={(ticker, pieId) => setPieChoices((known) => ({ ...known, [ticker]: pieId }))}
        skipped={skipped}
        invalid={invalid}
        leftOut={visibleInvalid}
        errorSort={errorSort}
        onErrorSort={sortErrorsBy}
      />
    </section>
  );
}
