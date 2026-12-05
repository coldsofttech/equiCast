import config from '../../../config/config.json';
import { periodStart } from '../../price/helpers/priceSeries.js';

// The longer of the price chart's periods; a dividend list is too sparse for a week or a month.
const PERIOD_KEYS = config.charts.dividends.periods;
const DEFAULT_PERIOD = config.charts.dividends.defaultPeriod;

/** @typedef {{ date: string, amount: number, converted?: number | null, currency?: string, rate?: number | null }} Payment */

export const today = () => new Date().toISOString().slice(0, 10);

/**
 * @param {number} value
 * @param {string} currency
 */
export function money(value, currency) {
  try {
    return new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency,
      currencyDisplay: 'narrowSymbol',
      minimumFractionDigits: 2,
      // Split-adjusted payments can be a fraction of a cent, so more than two digits are kept.
      maximumFractionDigits: 4,
    }).format(value);
  } catch {
    return value.toFixed(2);
  }
}

/** @param {string} iso */
export const longDate = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });

/** @param {string} iso */
export const shortDate = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { month: 'short', year: '2-digit' });

/**
 * How to value payments: in the user's currency when every payment has a rate for its day,
 * otherwise as paid, so one chart never mixes currencies.
 *
 * @param {Payment[]} payments
 * @param {string} target
 */
export function valuation(payments, target) {
  const converted = payments.length > 0 && payments.every((payment) => payment.converted != null);
  return {
    currency: converted ? target : (payments[payments.length - 1]?.currency ?? target),
    /** @param {Payment} payment */
    value: (payment) => (converted ? (payment.converted ?? payment.amount) : payment.amount),
    /**
     * What a payment was in its own currency, when that differs from the one shown.
     *
     * @param {Payment} payment
     */
    original: (payment) =>
      converted && payment.currency && payment.currency !== target
        ? { amount: payment.amount, currency: payment.currency }
        : null,
  };
}

/**
 * The periods worth offering, as on the price chart: each one up to the first that reaches back to
 * the first payment, or MAX as well when the record is longer than the longest.
 *
 * @param {Payment[]} payments
 * @param {string} today
 */
export function periodsFor(payments, today) {
  if (payments.length === 0) return [];
  const first = payments[0].date;
  const keys = [];
  for (const key of PERIOD_KEYS) {
    keys.push(key);
    const start = periodStart(key, today);
    if (start && start <= first) return keys;
  }
  return [...keys, 'MAX'];
}

/** @param {string[]} periods */
export const defaultPeriod = (periods) =>
  periods.includes(DEFAULT_PERIOD) ? DEFAULT_PERIOD : periods[periods.length - 1];

/**
 * The payments from the start of a period up to today.
 *
 * @param {Payment[]} payments
 * @param {string} period
 * @param {string} today
 */
export function withinPeriod(payments, period, today) {
  const start = period === 'MAX' ? null : periodStart(period, today);
  return start ? payments.filter((payment) => payment.date >= start) : payments;
}

/**
 * The total paid in each calendar year, oldest first.
 *
 * @param {Payment[]} payments
 * @param {(payment: Payment) => number} value
 */
export function totalsByYear(payments, value) {
  const years = new Map();
  for (const payment of payments) {
    const year = payment.date.slice(0, 4);
    years.set(year, (years.get(year) ?? 0) + value(payment));
  }
  return [...years].map(([year, total]) => ({ year, total }));
}

/**
 * A y-axis topping out at four equal steps of 1, 2 or 5 times a power of ten above the max.
 *
 * @param {number} max
 */
export function niceScale(max) {
  const raw = (max > 0 ? max : 1) / 4;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step =
    [1, 2, 5, 10].map((multiple) => multiple * power).find((size) => size >= raw) ?? power * 10;
  return { step, top: step * 4 };
}
