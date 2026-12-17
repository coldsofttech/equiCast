// Quick calls for a pie's page: its details, figures, quantities and icons, from stored data.
import { request } from '../core/api.js';

/** @param {number} accountId @param {number} pieId */
const base = (accountId, pieId) => `/users/me/accounts/${accountId}/pies/${pieId}`;

/**
 * The pie's own details and its account's name, with nothing valued.
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<{ id: number, name: string, description: string, icon: string | null,
 *   account_name: string, has_transactions: boolean }>}
 */
export const getPieInfo = (accountId, pieId) => request(`${base(accountId, pieId)}/info`);

/**
 * The pie's headline figures from the prices stored so far.
 * @param {number} accountId
 * @param {number} pieId
 */
export const getPieMetrics = (accountId, pieId) => request(`${base(accountId, pieId)}/metrics`);

/**
 * The pie's best and worst holding, largest weight, and realised and unrealised profit.
 * @param {number} accountId
 * @param {number} pieId
 */
export const getPieMetricDetails = (accountId, pieId) =>
  request(`${base(accountId, pieId)}/metrics/details`);

/**
 * Each symbol the pie holds with its quantity, nothing priced.
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<{ ticker: string, quantity: number }[]>}
 */
export const listPieHoldingQuantities = (accountId, pieId) =>
  request(`${base(accountId, pieId)}/holdings/quantities`);

/**
 * The icon link of each of the pie's holdings, from the stored market data; null where none yet.
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<{ icons: Record<string, string | null> }>} By upper-case symbol.
 */
export const getPieHoldingIcons = (accountId, pieId) =>
  request(`${base(accountId, pieId)}/holding-icons`);
