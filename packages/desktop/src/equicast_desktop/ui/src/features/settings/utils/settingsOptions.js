/** @typedef {[string, string]} Option */

/**
 * @param {any[]} items
 * @param {string} current
 * @returns {Option[]}
 */
export const choiceOptions = (items, current) =>
  items.length ? items.map(({ code, name }) => [code, name]) : [[current, current]];

/**
 * @param {any[]} currencies
 * @param {string} current
 * @returns {Option[]}
 */
export const currencyChoices = (currencies, current) =>
  currencies.length
    ? currencies.map(({ code, name, symbol }) => [code, `${symbol} ${code} — ${name}`])
    : [[current, current]];

/**
 * @param {any[]} windows
 * @param {string} current
 * @returns {Option[]}
 */
export const newsChoices = (windows, current) =>
  windows.length ? windows.map(({ days, name }) => [String(days), name]) : [[current, current]];

/**
 * @param {any[]} bands
 * @param {string} current
 * @returns {Option[]}
 */
export const taxBandChoices = (bands, current) =>
  bands.length
    ? bands.map(({ code, name, rate }) => [code, `${name} (${rate}%)`])
    : [[current, current]];
