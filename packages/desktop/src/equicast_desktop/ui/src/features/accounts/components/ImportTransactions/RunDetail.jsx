import { useEffect, useState } from 'react';
import { listImportRunHoldings, listImportRunTrades } from '../../../../api/accounts/index.js';
import { useInstrumentDetails } from '../../hooks/useInstrumentDetails.js';
import { HoldingTable, TradeTable } from '../ImportTables/ImportTables.jsx';

const TABS = /** @type {const} */ (['holdings', 'trades']);

/**
 * One import's holdings and trades, fetched the first time each tab is opened.
 *
 * @param {{ runId: number, currency: string }} props
 */
export function RunDetail({ runId, currency }) {
  const [tab, setTab] = useState(/** @type {'holdings' | 'trades'} */ ('holdings'));
  const [holdings, setHoldings] = useState(/** @type {any[] | null} */ (null));
  const [trades, setTrades] = useState(/** @type {any[] | null} */ (null));
  const [error, setError] = useState('');
  const details = useInstrumentDetails(
    [...(holdings ?? []), ...(trades ?? [])].map((row) => row.ticker),
  );

  useEffect(() => {
    if ((tab === 'holdings' ? holdings : trades) !== null) return;
    let live = true;
    const load = tab === 'holdings' ? listImportRunHoldings : listImportRunTrades;
    load(runId)
      .then((rows) => live && (tab === 'holdings' ? setHoldings(rows) : setTrades(rows)))
      .catch((err) => live && setError(err.message));
    return () => {
      live = false;
    };
  }, [tab, runId, holdings, trades]);

  const rows = tab === 'holdings' ? holdings : trades;
  return (
    <div className="import-accordion-panel">
      <div className="login-tabs" role="tablist" aria-label="Import details">
        {TABS.map((name) => (
          <button
            key={name}
            type="button"
            role="tab"
            aria-selected={tab === name}
            onClick={() => setTab(name)}
          >
            {name === 'holdings' ? 'Holdings' : 'Trades'}
          </button>
        ))}
      </div>
      {error && <p role="alert">{error}</p>}
      {!error && !rows && <p className="muted">Loading…</p>}
      {rows && rows.length === 0 && (
        <p className="muted">{tab === 'holdings' ? 'No holdings.' : 'No trades.'}</p>
      )}
      {rows && rows.length > 0 && tab === 'holdings' && (
        <HoldingTable holdings={rows} label="Holdings" currency={currency} details={details} />
      )}
      {rows && rows.length > 0 && tab === 'trades' && (
        <TradeTable
          trades={rows.map((trade, index) => ({
            ...trade,
            row_number: index,
            no_of_shares: trade.quantity,
            average_price: trade.cost_price ?? trade.price,
          }))}
          label="Trades"
          currency={currency}
          details={details}
        />
      )}
    </div>
  );
}
