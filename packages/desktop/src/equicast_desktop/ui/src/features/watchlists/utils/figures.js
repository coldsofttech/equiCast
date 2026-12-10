import config from '../../../config/config.json';
import { formatPrice } from '../../../utils/format.js';

const { fineBelow, fineDecimals } = config.watchlists;
const PRICE_DECIMALS = config.format.priceDecimals;

/**
 * A price. An index or a currency pair is not money, which an empty currency marks.
 * @param {number | null | undefined} value
 * @param {string | undefined} currency
 */
export function formatFigure(value, currency) {
  if (value == null || currency !== '') return formatPrice(value, currency);
  return value.toLocaleString(undefined, {
    maximumFractionDigits: Math.abs(value) < fineBelow ? fineDecimals : PRICE_DECIMALS,
  });
}
