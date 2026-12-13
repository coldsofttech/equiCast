// Calls to the pie and account risk endpoints.
import { request } from '../core/api.js';

/**
 * @typedef {import('../../shared/components/RiskDetails/RiskDetails.jsx').Risk & {
 *   total: number,
 *   coverage: number,
 *   unrated: { symbol: string, name: string, percent: number | null, reason: string }[],
 *   pro_locked: boolean,
 *   composition: { level: number | null, name: string, percent: number }[] | null,
 *   contributors: { symbol: string, name: string, level: number | null, percent: number,
 *     contribution: number }[] | null,
 * }} PortfolioRisk
 */

/**
 * @param {number} accountId
 * @returns {Promise<PortfolioRisk>}
 */
export const getAccountRisk = (accountId) => request(`/users/me/accounts/${accountId}/risk`);

/**
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<PortfolioRisk>}
 */
export const getPieRisk = (accountId, pieId) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/risk`);
