// Calls to how a pie's value is spread across sectors.
import { request } from '../core/api.js';

/**
 * @typedef {{name: string, value: number, percent: number}} Weight
 * @typedef {Weight & {industries: Weight[]}} SectorWeight
 * @typedef {{symbol: string, value: number | null, reason: string}} Unclassified
 * @typedef {{direct: number, funds: number, non_equity: number, unclassified: number}} Coverage
 * @typedef {{groups: number, largest: number, largest_name: string, coverage: number,
 *   label: string | null, effective_number?: number | null, top3_share?: number | null}} Concentration
 * @typedef {{total: number, sectors: SectorWeight[], buckets?: Weight[],
 *   unclassified?: Unclassified[], coverage?: Coverage, sector_concentration?: Concentration,
 *   industry_concentration?: Concentration}} SectorAllocationData
 */

/**
 * The pie's current value spread across sectors and their industries, in the user's currency.
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<SectorAllocationData>}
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
