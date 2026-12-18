/**
 * @typedef {{ id: number, value: number, cost?: number, profit: number, profit_pct: number,
 *   holdings_count: number, today_change?: number | null }} RankedAccount
 */

/**
 * The number each sort ranks by, highest first. A missing number ranks last.
 * @type {Map<string, (account: RankedAccount) => number | null | undefined>}
 */
const RANKS = new Map(
  Object.entries({
    value: (account) => account.value,
    invested: (account) => account.cost ?? account.value - account.profit,
    profit: (account) => account.profit,
    loss: (account) => -account.profit,
    return_best: (account) => account.profit_pct,
    return_worst: (account) => -account.profit_pct,
    day_change: (account) => (account.today_change == null ? null : Math.abs(account.today_change)),
    holdings: (account) => account.holdings_count,
  }),
);

/**
 * The accounts ranked by the chosen sort, then cut to `count`. Ties keep the larger account first.
 *
 * @template {RankedAccount} T
 * @param {T[]} accounts
 * @param {string} sort One of the ids in `dashboard.accountSorts`; an unknown one ranks by value.
 * @param {number} count
 * @returns {T[]}
 */
export function topAccounts(accounts, sort, count) {
  const rank = RANKS.get(sort) ?? RANKS.get('value');
  return [...accounts]
    .sort((a, b) => {
      const left = rank(a);
      const right = rank(b);
      if (left == null || right == null) return (left == null) - (right == null);
      return right - left || b.value - a.value;
    })
    .slice(0, count);
}
