import { formatMoneyCompact, moneyFormat } from '../../../utils/format.js';

const HIDDEN = '••••••';

/**
 * The account's headline figures as the items of a summary strip.
 *
 * @param {{ value: number, invested: number, profit: number, profit_pct: number,
 *   holdings_count: number, income: number }} metrics
 * @param {boolean} pricing Whether some price is still on its way, so profit or loss is not final.
 * @param {string} currency
 * @param {boolean} hidden Whether balances are hidden.
 * @param {import('../hooks/useAccountToday.js').AccountToday | null} [today] Today's change; a
 *   skeleton while it loads.
 * @returns {import('../../../shared/components/SummaryStrip/SummaryStrip.jsx').SummaryItem[]}
 */
export function metricsItems(metrics, pricing, currency, hidden, today = null) {
  const format = moneyFormat(currency);
  const money = (/** @type {number} */ amount) => (hidden ? HIDDEN : format(amount));
  const compact = (/** @type {number} */ amount) =>
    hidden ? HIDDEN : formatMoneyCompact(amount, currency);
  const { profit, profit_pct: pct } = metrics;
  const sign = profit < 0 ? '-' : '+';
  /** @param {string} done @param {string} [fallback] */
  const unlessPricing = (done, fallback = 'Loading…') =>
    hidden ? HIDDEN : pricing ? fallback : done;
  return [
    { label: 'Value', value: money(metrics.value), short: compact(metrics.value) },
    { label: 'Invested', value: money(metrics.invested), short: compact(metrics.invested) },
    { label: 'Holdings', value: String(metrics.holdings_count) },
    todayItem(today, money, compact, hidden),
    {
      label: 'Profit / loss',
      value: unlessPricing(`${sign}${money(Math.abs(profit))}`),
      short: unlessPricing(`${sign}${compact(Math.abs(profit))}`),
      pct: hidden ? '••••' : pricing ? '' : `${sign}${Math.abs(pct).toFixed(1)}%`,
      profit: pricing ? 0 : profit,
      loading: pricing && !hidden,
    },
    { label: 'Income / dividends', value: money(metrics.income) },
  ];
}

/**
 * The Today tile: a skeleton until the change is known, then a dash if there is none.
 *
 * @param {import('../hooks/useAccountToday.js').AccountToday | null} today
 * @param {(amount: number) => string} money
 * @param {(amount: number) => string} compact
 * @param {boolean} hidden
 */
function todayItem(today, money, compact, hidden) {
  if (!today) return { label: 'Today', value: 'Loading…', loading: !hidden };
  const change = today.today_change ?? null;
  if (change === null) return { label: 'Today', value: '—' };
  const sign = change < 0 ? '-' : '+';
  const pct = Math.abs(today?.today_pct ?? 0).toFixed(2);
  return {
    label: 'Today',
    value: `${sign}${money(Math.abs(change))}`,
    short: `${sign}${compact(Math.abs(change))}`,
    pct: hidden ? '••••' : `${sign}${pct}%`,
    profit: change,
  };
}
