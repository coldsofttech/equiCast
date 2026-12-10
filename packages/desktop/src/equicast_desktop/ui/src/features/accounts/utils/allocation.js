// Pie allocations are percentages with up to 2 decimals, so they are summed as whole hundredths
// of a percent (10000 = 100%) to avoid floating-point drift.

export const FULL = 10000;

/**
 * Parse what was typed into an allocation box.
 *
 * @param {string} text
 * @returns {number | null} Hundredths of a percent, or null if it is not a number with at most
 *   2 decimals.
 */
export function toHundredths(text) {
  const trimmed = text.trim();
  const [whole, fraction = '0', ...extra] = trimmed.split('.');
  if (extra.length > 0 || !/^\d{1,3}$/.test(whole) || !/^\d{1,2}$/.test(fraction)) return null;
  return Math.round(Number(trimmed) * 100);
}

/**
 * @param {number} hundredths
 * @returns {string} The percentage as text, such as "33.33".
 */
export const fromHundredths = (hundredths) => (hundredths / 100).toFixed(2);

/**
 * Scale amounts so they total exactly 100%, keeping their ratios. Each is rounded down to 2
 * decimals and the last non-zero one takes the remainder; zeros stay zero.
 *
 * @param {number[]} amounts Any non-negative amounts.
 * @returns {number[] | null} Hundredths of a percent, or null if the amounts total nothing.
 */
export function scaleToFull(amounts) {
  const total = amounts.reduce((sum, amount) => sum + amount, 0);
  if (total <= 0) return null;
  const parts = amounts.map((amount) => Math.floor((amount * FULL) / total));
  const last = amounts.findLastIndex((amount) => amount > 0);
  const remainder = FULL - parts.reduce((sum, part) => sum + part, 0);
  return parts.map((part, index) => (index === last ? part + remainder : part));
}

/**
 * Split 100% into `count` equal parts of 2 decimals; the last part takes the remainder, so the
 * parts always total exactly 100%.
 *
 * @param {number} count
 * @returns {number[]} Hundredths of a percent.
 */
export function splitEvenly(count) {
  if (count <= 0) return [];
  const share = Math.floor(FULL / count);
  const parts = Array.from({ length: count }, () => share);
  parts[count - 1] += FULL - share * count;
  return parts;
}
