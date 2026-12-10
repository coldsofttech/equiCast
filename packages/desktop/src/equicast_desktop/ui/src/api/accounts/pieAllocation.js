// Calls to how a pie's value is spread across sectors.
import { request } from '../core/api.js';

/**
 * @typedef {{name: string, value: number, percent: number}} Weight
 * @typedef {Weight & {industries: Weight[]}} SectorWeight
 */

/**
 * The pie's current value spread across sectors and their industries, in the user's currency.
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<{total: number, sectors: SectorWeight[]}>}
 */
export const getPieSectorAllocation = (accountId, pieId) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/sector-allocation`);

/**
 * The pie's compound annual growth over each trailing window, in years, or null where too little
 * of its value has that much history.
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<{cagr: Record<number, number | null>}>}
 */
export const getPieCagr = (accountId, pieId) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/cagr`);

/**
 * @typedef {{total: number, items: Weight[]}} Allocation
 */

/**
 * The pie's current value spread across asset classes (stocks, ETFs, funds and so on).
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<Allocation>}
 */
export const getPieAssetAllocation = (accountId, pieId) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/asset-allocation`);

/**
 * The pie's current value spread across market cap bands, largest company first.
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<Allocation>}
 */
export const getPieMarketCapAllocation = (accountId, pieId) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/market-cap-allocation`);
