import { useState } from 'react';
import { ImportAccordion } from '../ImportAccordion/ImportAccordion.jsx';
import { TradeTable } from '../ImportTables/ImportTables.jsx';

/**
 * The trades a file would add, and the ones already imported, each in its own section. Nothing
 * shows for a file of positions.
 *
 * @param {{ isTrades: boolean, trades: object[], duplicates: object[],
 *   details: Record<string, { name: string, type: string, icon: string, currency: string }>,
 *   currency: string, onShowTrades: (tickers: string[]) => void,
 *   onShowDuplicates: (tickers: string[]) => void }} props
 */
export function TradeSections({
  isTrades,
  trades,
  duplicates,
  details,
  currency,
  onShowTrades,
  onShowDuplicates,
}) {
  const [tradesOpen, setTradesOpen] = useState(false);
  const [duplicatesOpen, setDuplicatesOpen] = useState(false);
  return (
    <>
      {isTrades && (
        <ImportAccordion
          id="import-trades"
          title="Trades to add"
          count={trades.length}
          open={tradesOpen}
          onToggle={() => setTradesOpen((open) => !open)}
        >
          {trades.length === 0 ? (
            <p className="muted">No new trades.</p>
          ) : (
            <TradeTable
              trades={trades}
              label="Trades to add"
              currency={currency}
              details={details}
              onPage={onShowTrades}
            />
          )}
        </ImportAccordion>
      )}

      {isTrades && (
        <ImportAccordion
          id="import-duplicates"
          title="Already imported"
          count={duplicates.length}
          open={duplicatesOpen}
          onToggle={() => setDuplicatesOpen((open) => !open)}
        >
          {duplicates.length === 0 ? (
            <p className="muted">No trades were already imported.</p>
          ) : (
            <TradeTable
              trades={duplicates}
              label="Already imported"
              currency={currency}
              details={details}
              onPage={onShowDuplicates}
            />
          )}
        </ImportAccordion>
      )}
    </>
  );
}
