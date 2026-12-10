// Calls to the Screener: filtering the market, and refreshing its data.
import { request } from '../core/api.js';

/** @param {URLSearchParams} params Screener filters, sort and page. */
export const screenMarket = (params) => request(`/market/screener?${params}`);

/**
 * @param {string} type What is screened, such as ETF.
 * @param {string} [region] A country code, to list only its exchanges.
 */
export const getScreenerExchanges = (type, region) =>
  request(
    `/market/screener/exchanges?type=${type}${region ? `&region=${encodeURIComponent(region)}` : ''}`,
  );

/** The sectors stocks are in, with how many stocks each has. */
export const getScreenerSectors = () => request('/market/screener/sectors');

/**
 * The fund families of a type's ETFs or funds, with how many each has.
 * @param {string} type
 */
export const getScreenerFamilies = (type) =>
  request(`/market/screener/families?type=${encodeURIComponent(type)}`);

/**
 * The fund categories of a type's ETFs or funds, with how many each has.
 * @param {string} type
 */
export const getScreenerCategories = (type) =>
  request(`/market/screener/categories?type=${encodeURIComponent(type)}`);

/**
 * The industries stocks are in, with how many stocks each has.
 * @param {string} [sector] Only this sector's industries.
 */
export const getScreenerIndustries = (sector) =>
  request(`/market/screener/industries${sector ? `?sector=${encodeURIComponent(sector)}` : ''}`);

/** Whether the Screener's data is refreshing, how far along, and when it last finished. */
export const getScreenerStatus = () => request('/market/screener/status');

/** @param {number} threads How many requests to the data vendor run at once; 0 is one after another. */
export const setScreenerThreads = (threads) =>
  request('/market/screener/threads', { method: 'PUT', body: JSON.stringify({ threads }) });

/** The user's scope: which securities get a website, growth and chart looked up. */
export const getScreenerScope = () => request('/market/screener/scope');

/**
 * Saves the scope; the lookups for what it adds start in the background.
 * @param {{everything: boolean, rules: {field: string, values: string[]}[], limit: number | null}} scope
 */
export const saveScreenerScope = (scope) =>
  request('/market/screener/scope', { method: 'PUT', body: JSON.stringify(scope) });

/** What each scope rule can be set to, with how many securities have each value. */
export const getScreenerScopeOptions = () => request('/market/screener/scope/options');

/**
 * What a scope would cover: securities in scope, those still to look up and about how long.
 * @param {{everything: boolean, rules: {field: string, values: string[]}[], limit: number | null}} scope
 */
export const previewScreenerScope = (scope) =>
  request('/market/screener/scope/preview', { method: 'POST', body: JSON.stringify(scope) });

/** Starts refreshing the Screener's data in the background. */
export const refreshScreener = () => request('/market/screener/refresh', { method: 'POST' });

/** Clears the user's Screener data and downloads it again for their scope. */
export const resetScreener = () => request('/market/screener/reset', { method: 'POST' });

/** @param {'daily'|'weekly'|'manual'} mode When the Screener's data refreshes on its own. */
export const setScreenerRefreshMode = (mode) =>
  request('/market/screener/refresh-mode', { method: 'PUT', body: JSON.stringify({ mode }) });
