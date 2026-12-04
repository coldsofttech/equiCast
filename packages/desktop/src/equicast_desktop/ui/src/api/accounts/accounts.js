// Calls to a user's accounts and the holdings and pies inside them.
import { request } from '../core/api.js';

/** @param {number} userId */
export const listAccounts = (userId) => request(`/users/${userId}/accounts`);

/**
 * @param {number} userId
 * @param {{name: string, description: string, account_type: string, vendor: string, icon: string | null}} account
 */
export const createAccount = (userId, account) =>
  request(`/users/${userId}/accounts`, {
    method: 'POST',
    body: JSON.stringify(account),
  });

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const getAccount = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}`);

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {{name: string, description: string, account_type: string, vendor: string, icon: string | null}} account
 */
export const updateAccount = (userId, accountId, account) =>
  request(`/users/${userId}/accounts/${accountId}`, {
    method: 'PUT',
    body: JSON.stringify(account),
  });

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const removeAccount = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}`, { method: 'DELETE' });

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const listHoldings = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}/holdings`);

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {{ticker: string, name: string, exchange: string, instrument_type: string, website: string}} holding
 */
export const createHolding = (userId, accountId, holding) =>
  request(`/users/${userId}/accounts/${accountId}/holdings`, {
    method: 'POST',
    body: JSON.stringify(holding),
  });

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const listPies = (userId, accountId) =>
  request(`/users/${userId}/accounts/${accountId}/pies`);

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {{name: string, description: string, icon: string | null}} pie
 */
export const createPie = (userId, accountId, pie) =>
  request(`/users/${userId}/accounts/${accountId}/pies`, {
    method: 'POST',
    body: JSON.stringify(pie),
  });
