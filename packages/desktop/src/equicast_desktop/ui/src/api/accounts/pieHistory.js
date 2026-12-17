// Calls to a pie's value over time.
import { request } from '../core/api.js';

/**
 * The pie's worth and cost on each trading day, in the user's currency.
 * @param {number} accountId
 * @param {number} pieId
 */
export const getPieValueHistory = (accountId, pieId) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/value-history`);

/**
 * The pie's worth and cost at each intraday bar, in the user's currency.
 * @param {number} accountId
 * @param {number} pieId
 * @param {'5m' | '1h'} interval
 */
export const getPieValueIntraday = (accountId, pieId, interval) =>
  request(
    `/users/me/accounts/${accountId}/pies/${pieId}/value-history/intraday?interval=${interval}`,
  );

/**
 * What the pie's sells locked in and its change since the previous close.
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<{ realised: number, today_change: number | null, today_pct: number | null }>}
 */
export const getPieSummary = (accountId, pieId) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/summary`);

/**
 * The pie's change since the previous close, and that change as a percentage.
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<{ change: number | null, pct: number | null }>}
 */
export const getPieToday = (accountId, pieId) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/today`);
