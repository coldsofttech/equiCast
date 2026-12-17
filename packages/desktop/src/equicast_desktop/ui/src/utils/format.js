import config from '../config/config.js';

const compactNumber = new Intl.NumberFormat(undefined, {
  notation: 'compact',
  maximumFractionDigits: config.format.compactDigits,
});

const compactDollars = new Intl.NumberFormat(undefined, {
  style: 'currency',
  currency: 'USD',
  notation: 'compact',
  maximumFractionDigits: config.format.compactDigits,
});

/** @type {Map<string, Intl.NumberFormat>} */
const compactMoneyFormats = new Map();

/** @type {Map<string, Intl.NumberFormat>} */
const currencyFormats = new Map();

/**
 * A reusable money formatter (narrow symbol) for a currency, built once per currency.
 * @param {string} currency
 * @returns {(amount: number) => string}
 */
export function moneyFormat(currency) {
  let format = currencyFormats.get(currency);
  if (!format) {
    format = new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency,
      currencyDisplay: 'narrowSymbol',
    });
    currencyFormats.set(currency, format);
  }
  const cached = format;
  return (amount) => cached.format(amount);
}

/**
 * A gain or loss as text: `+£12.00 (+1.5%)`.
 * @param {(amount: number) => string} money
 * @param {number} amount
 * @param {number} pct The percentage, already multiplied by 100.
 */
export function changeText(money, amount, pct) {
  const sign = amount < 0 ? '-' : '+';
  return `${sign}${money(Math.abs(amount))} (${sign}${Math.abs(pct).toFixed(1)}%)`;
}

export const MINOR_UNITS = new Set(config.format.minorUnits);

/**
 * A price in the currency it is quoted in; pence and the like, and unknown codes, show the code.
 * @param {number | null | undefined} price
 * @param {string | null | undefined} currency
 */
export function formatPrice(price, currency) {
  if (price == null) return '—';
  if (currency && MINOR_UNITS.has(currency)) return `${price.toFixed(2)} ${currency}`;
  try {
    return new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency: currency || 'USD',
      maximumFractionDigits:
        price < config.format.smallPriceBelow
          ? config.format.smallPriceDecimals
          : config.format.priceDecimals,
    }).format(price);
  } catch {
    return `${price.toFixed(2)} ${currency}`;
  }
}

/**
 * A size in US dollars, shortened: $2.4T, $85.3B.
 * @param {number | null | undefined} value
 */
export function formatSize(value) {
  return value == null ? '—' : compactDollars.format(value);
}

/** @param {number | null | undefined} value */
export function formatCompact(value) {
  return value == null ? '—' : compactNumber.format(value);
}

/**
 * An amount in a currency, shortened (£1.5K) for a place too narrow for the full figure.
 * @param {number} amount
 * @param {string} currency
 */
export function formatMoneyCompact(amount, currency) {
  let format = compactMoneyFormats.get(currency);
  if (!format) {
    format = new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency,
      currencyDisplay: 'narrowSymbol',
      notation: 'compact',
      maximumFractionDigits: config.format.compactDigits,
    });
    compactMoneyFormats.set(currency, format);
  }
  return format.format(amount);
}

/** @param {number} value */
export const percent = (value) => `${(value * 100).toFixed(2)}%`;
/** @param {number} value */
export const ratio = (value) => value.toFixed(2);
/** @param {number} value */
export const oneDecimal = (value) => `${(value * 100).toFixed(1)}%`;

/**
 * Builds a plain (ungrouped) number formatter capped at a number of decimals.
 * @param {number} digits
 */
const capped = (digits) =>
  new Intl.NumberFormat(undefined, { maximumFractionDigits: digits, useGrouping: false });

const sharesFormat = capped(config.imports.shareDecimals);
const rateFormat = capped(config.imports.fxDecimals);

/**
 * A share count for display, to at most the configured decimals.
 * @param {number} value
 */
export const formatShares = (value) => sharesFormat.format(value);

/**
 * An FX rate for display, to at most the configured decimals.
 * @param {number} value
 */
export const formatRate = (value) => rateFormat.format(value);
