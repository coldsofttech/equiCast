// Calls to an account's value over time, with its direct holdings and pies together.
import { request } from '../core/api.js';

/**
 * The account's worth and cost on each trading day, in the user's currency.
 * @param {number} accountId
 */
export const getAccountValueHistory = (accountId) =>
  request(`/users/me/accounts/${accountId}/value-history`);

/**
 * The account's worth and cost at each intraday bar, in the user's currency.
 * @param {number} accountId
 * @param {'5m' | '1h'} interval
 */
export const getAccountValueIntraday = (accountId, interval) =>
  request(`/users/me/accounts/${accountId}/value-history/intraday?interval=${interval}`);

/**
 * What the account's sells locked in and its change since the previous close.
 * @param {number} accountId
 * @returns {Promise<{ realised: number, today_change: number | null, today_pct: number | null }>}
 */
export const getAccountSummary = (accountId) => request(`/users/me/accounts/${accountId}/summary`);

/**
 * The account's change since the previous close, and that change as a percentage.
 * @param {number} accountId
 * @returns {Promise<{ change: number | null, pct: number | null }>}
 */
export const getAccountToday = (accountId) => request(`/users/me/accounts/${accountId}/today`);
