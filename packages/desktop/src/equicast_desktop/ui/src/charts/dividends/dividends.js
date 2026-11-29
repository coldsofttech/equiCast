import { periodStart } from '../price/priceSeries.js';

// The longer of the price chart's periods; a dividend list is too sparse for a week or a month.
const PERIOD_KEYS = ['1Y', '2Y', '3Y', '5Y', '10Y'];
const DEFAULT_PERIOD = '5Y';

/**
 * How to value payments: in the user's currency when every payment has a rate for its day,
 * otherwise as paid, so one chart never mixes currencies.
 */
export function valuation(payments, target) {
  const converted = payments.length > 0 && payments.every((payment) => payment.converted != null);
  return {
    currency: converted ? target : (payments[payments.length - 1]?.currency ?? target),
    value: (payment) => (converted ? payment.converted : payment.amount),
    /** What a payment was in its own currency, when that differs from the one shown. */
    original: (payment) =>
      converted && payment.currency && payment.currency !== target
        ? { amount: payment.amount, currency: payment.currency }
        : null,
  };
}

/**
 * The periods worth offering, as on the price chart: each one up to the first that reaches back to
 * the first payment, or MAX as well when the record is longer than the longest.
 */
export function periodsFor(payments, today) {
  if (payments.length === 0) return [];
  const first = payments[0].date;
  const keys = [];
  for (const key of PERIOD_KEYS) {
    keys.push(key);
    if (periodStart(key, today) <= first) return keys;
  }
  return [...keys, 'MAX'];
}

export const defaultPeriod = (periods) =>
  periods.includes(DEFAULT_PERIOD) ? DEFAULT_PERIOD : periods[periods.length - 1];

/** The payments from the start of a period up to today. */
export function withinPeriod(payments, period, today) {
  const start = period === 'MAX' ? null : periodStart(period, today);
  return start ? payments.filter((payment) => payment.date >= start) : payments;
}

/** The total paid in each calendar year, oldest first. */
export function totalsByYear(payments, value) {
  const years = new Map();
  for (const payment of payments) {
    const year = payment.date.slice(0, 4);
    years.set(year, (years.get(year) ?? 0) + value(payment));
  }
  return [...years].map(([year, total]) => ({ year, total }));
}

/** A y-axis topping out at four equal steps of 1, 2 or 5 times a power of ten above the max. */
export function niceScale(max) {
  const raw = (max > 0 ? max : 1) / 4;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((multiple) => multiple * power).find((size) => size >= raw);
  return { step, top: step * 4 };
}
