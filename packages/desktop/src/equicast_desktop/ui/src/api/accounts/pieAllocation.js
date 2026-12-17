// Calls to how a pie's value is spread across sectors.
import { request } from '../core/api.js';
import { untilStored } from '../core/pending.js';

/**
 * @typedef {{name: string, value: number, percent: number,
 *   rounded_percent?: number | null}} Weight
 * @typedef {Weight & {industries: Weight[]}} SectorWeight
 * @typedef {{symbol: string, value: number | null, reason: string}} Unclassified
 * @typedef {{direct: number, funds: number, non_equity: number, unclassified: number}} Coverage
 * @typedef {{groups: number, coverage: number, label: string | null, largest?: number | null,
 *   largest_name?: string | null, effective_number?: number | null,
 *   top3_share?: number | null}} Concentration
 * @typedef {{concentration: Concentration, sectors: SectorWeight[]}} IndustrySection
 * @typedef {{sector: string, contributors: {symbol: string, value: number, percent: number,
 *   via_fund: boolean}[]}} SectorContributors
 * @typedef {{total: number, sectors: Weight[], buckets?: Weight[],
 *   unclassified?: Unclassified[], coverage?: Coverage, sector_concentration?: Concentration,
 *   pro_locked?: boolean, contributors?: SectorContributors[] | null,
 *   industries?: IndustrySection | null, as_of?: string | null, stale?: boolean}} SectorAllocationData
 */

/**
 * The pie's current value spread across sectors, in the user's currency.
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<SectorAllocationData>}
 */
export const getPieSectorAllocation = (accountId, pieId) =>
  untilStored(() => request(`/users/me/accounts/${accountId}/pies/${pieId}/sector-allocation`));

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
  untilStored(() => request(`/users/me/accounts/${accountId}/pies/${pieId}/asset-allocation`));

/**
 * The pie's current value spread across market cap bands, largest company first.
 * @param {number} accountId
 * @param {number} pieId
 * @returns {Promise<Allocation>}
 */
export const getPieMarketCapAllocation = (accountId, pieId) =>
  untilStored(() => request(`/users/me/accounts/${accountId}/pies/${pieId}/market-cap-allocation`));
