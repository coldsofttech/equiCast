import { awaitsPrice } from './sortHoldings.js';

/**
 * A value that changes when what a pie holds changes, and once when its prices are all in, but not
 * while prices trickle in. Panels that depend on it reload on those changes only.
 *
 * @param {{ symbol: string, quantity: number, price?: number | null }[]} holdings
 * @param {boolean} loaded Whether the holdings have answered.
 * @param {number} version Goes up on changes made on the page, such as a trade.
 * @returns {string | null} Null until the holdings have loaded.
 */
export function pieDataKey(holdings, loaded, version) {
  if (!loaded) return null;
  const held = holdings.map((h) => `${h.symbol}:${h.quantity}`).join(',');
  return `${version}|${holdings.some(awaitsPrice) ? 'pricing' : 'priced'}|${held}`;
}
