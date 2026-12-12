// How a share of a whole is worked out and shown.

/**
 * @param {number} value From 0 to 100.
 * @returns {string} One decimal below 10%, and `<0.1%` for a sliver.
 */
export const percentText = (value) => {
  if (value > 0 && value < 0.1) return '<0.1%';
  return `${value.toFixed(value >= 10 ? 0 : 1)}%`;
};

/**
 * Each value's share of their total, rounded to one decimal so the shares add up to 100 (largest
 * remainder).
 * @param {number[]} values
 * @returns {number[]} In the order of `values`.
 */
export function roundedPercents(values) {
  const whole = values.reduce((sum, value) => sum + value, 0);
  if (!(whole > 0)) return values.map(() => 0);
  const exact = values.map((value) => (value / whole) * 1000);
  const tenths = exact.map(Math.floor);
  const left = 1000 - tenths.reduce((sum, value) => sum + value, 0);
  const bumped = new Set(
    exact
      .map((value, index) => [value - Math.floor(value), index])
      .sort((a, b) => b[0] - a[0])
      .slice(0, left)
      .map(([, index]) => index),
  );
  return tenths.map((value, index) => (value + (bumped.has(index) ? 1 : 0)) / 10);
}
