import { formatMoneyCompact } from '../../../utils/format.js';

const HIDDEN = '••••••';

/**
 * The account's headline figures as the items of a summary strip.
 *
 * @param {{ value: number, invested: number, profit: number, profit_pct: number,
 *   holdings_count: number, income: number }} metrics
 * @param {boolean} pricing Whether some price is still on its way, so profit or loss is not final.
 * @param {string} currency
 * @param {boolean} hidden Whether balances are hidden.
 * @returns {import('../../../shared/components/SummaryStrip/SummaryStrip.jsx').SummaryItem[]}
 */
export function metricsItems(metrics, pricing, currency, hidden) {
  const format = new Intl.NumberFormat(undefined, {
    style: 'currency',
    currency,
    currencyDisplay: 'narrowSymbol',
  });
  const money = (/** @type {number} */ amount) => (hidden ? HIDDEN : format.format(amount));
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
