import { awaitsPrice } from './sortHoldings.js';

/**
 * A value that changes when what an account holds changes, and once when its prices are all in,
 * but not while prices trickle in. Panels that depend on it reload on those changes only.
 *
 * @param {{ unpriced_count?: number } | null} account
 * @param {{ ticker: string, quantity: number, price?: number | null }[]} holdings
 * @param {{ id: number, holdings: { symbol: string, quantity: number }[] }[]} pies
 * @param {number} version Goes up on changes made on the page, such as a trade.
 * @returns {string | null} Null until the account has loaded.
 */
export function accountDataKey(account, holdings, pies, version) {
  if (!account) return null;
  const direct = holdings.map((h) => `${h.ticker}:${h.quantity}`).join(',');
  const inPies = pies
    .map((p) => `${p.id}[${p.holdings.map((h) => `${h.symbol}:${h.quantity}`).join(',')}]`)
    .join(',');
  const priced = !(account.unpriced_count > 0 || holdings.some(awaitsPrice));
  return `${version}|${priced ? 'priced' : 'pricing'}|${direct}|${inPies}`;
}
