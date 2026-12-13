import { MINOR_UNITS } from '../../../utils/format.js';

/**
 * The average price paid, in the unit the listing's chart is drawn in.
 * @param {{ averagePrice: number, baseAveragePrice?: number | null } | null | undefined} owned
 * @param {string | undefined} currency The listing's quoted currency, such as `GBp`.
 * @returns {number | null}
 */
export function chartAverage(owned, currency) {
  if (!owned) return null;
  const average = owned.baseAveragePrice ?? owned.averagePrice;
  if (!currency || !MINOR_UNITS.has(currency)) return average;
  // The Kuwaiti dinar has 1,000 fils; every other minor unit here is a hundredth.
  return average * (currency === 'KWF' ? 1000 : 100);
}
