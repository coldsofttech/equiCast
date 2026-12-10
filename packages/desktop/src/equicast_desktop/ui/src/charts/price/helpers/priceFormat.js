/** @param {number} value */
export const price = (value) =>
  value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** @param {number} value A fractional change, e.g. 0.05 for 5%. */
export const change = (value) => `${value >= 0 ? '▲' : '▼'} ${Math.abs(value * 100).toFixed(1)}%`;
