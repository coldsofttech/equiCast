import { useMemo } from 'react';
import { accountStats } from '../utils/accountSummary.js';
import { sortHoldings } from '../utils/sortHoldings.js';
import { useHoldingIcons } from './useHoldingIcons.js';

/**
 * What the account page works out from what it holds, kept between renders so a refresh that
 * changes only prices does not redo it all.
 *
 * @param {{ symbol: string }[]} combined Everything held, directly and through pies.
 * @param {{ ticker: string }[]} holdings The direct holdings.
 * @param {{ name: string }[]} pies
 * @param {{ holdings: import('../utils/sortHoldings.js').HoldingSort, pies: import('../utils/sortHoldings.js').HoldingSort }} sorts
 */
export function useAccountDerived(combined, holdings, pies, sorts) {
  const held = useMemo(
    () => new Set(holdings.map((holding) => holding.ticker.toUpperCase())),
    [holdings],
  );
  // The pie symbols that are not also held directly, which have no name or icon of their own.
  const lookups = useMemo(
    () => combined.map((item) => item.symbol).filter((symbol) => !held.has(symbol)),
    [combined, held],
  );
  const stats = useMemo(
    () => accountStats(combined, pies, holdings.length),
    [combined, pies, holdings.length],
  );
  const sortedPies = useMemo(
    () =>
      sortHoldings(
        pies.map((pie) => ({ ...pie, ticker: pie.name, price: 1 })),
        sorts.pies,
      ),
    [pies, sorts.pies],
  );
  const sortedHoldings = useMemo(
    () => sortHoldings(holdings, sorts.holdings),
    [holdings, sorts.holdings],
  );
  return { lookups, stats, sortedPies, sortedHoldings };
}

/**
 * The name and icon of every symbol on the page: a looked-up one for a pie symbol, and what the
 * holding itself carries for a direct holding, which wins. A direct holding with no icon of its own
 * gets the one stored in the market data, which loads in the background.
 *
 * @param {Record<string, { name: string, icon: string }>} details Looked up, by symbol.
 * @param {{ ticker: string, name: string, icon_url: string }[]} holdings
 * @param {number} accountId
 * @returns {Record<string, { name: string, icon_url: string }>} By upper-case symbol.
 */
export function useInstrumentLabels(details, holdings, accountId) {
  const stored = useHoldingIcons(accountId, holdings);
  return useMemo(
    () => ({
      ...Object.fromEntries(
        Object.entries(details).map(([symbol, d]) => [
          symbol.toUpperCase(),
          { name: d.name, icon_url: d.icon },
        ]),
      ),
      ...Object.fromEntries(
        holdings.map((h) => [
          h.ticker.toUpperCase(),
          { name: h.name, icon_url: h.icon_url || stored[h.ticker.toUpperCase()] || '' },
        ]),
      ),
    }),
    [details, holdings, stored],
  );
}
