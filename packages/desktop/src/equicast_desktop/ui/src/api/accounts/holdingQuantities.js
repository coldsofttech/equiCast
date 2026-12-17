// Calls to the amounts held directly in an account.
import { request } from '../core/api.js';

/**
 * Each ticker held in an account with its quantity, read from stored data without pricing.
 * @param {number} accountId
 * @returns {Promise<{ ticker: string, quantity: number }[]>}
 */
export const listHoldingQuantities = (accountId) =>
  request(`/users/me/accounts/${accountId}/holdings/quantities`);
