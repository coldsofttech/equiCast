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
 * The industries stocks are in, with how many stocks each has.
 * @param {string} [sector] Only this sector's industries.
 */
export const getScreenerIndustries = (sector) =>
  request(
    `/market/screener/industries${sector ? `?sector=${encodeURIComponent(sector)}` : ''}`,
  );

/** Whether the Screener's data is refreshing, how far along, and when it last finished. */
export const getScreenerStatus = () => request('/market/screener/status');

/** @param {number} threads How many requests to the data vendor run at once; 0 is one after another. */
export const setScreenerThreads = (threads) =>
  request('/market/screener/threads', { method: 'PUT', body: JSON.stringify({ threads }) });

/** Starts refreshing the Screener's data in the background. */
export const refreshScreener = () => request('/market/screener/refresh', { method: 'POST' });

/** @param {'daily'|'weekly'|'manual'} mode When the Screener's data refreshes on its own. */
export const setScreenerRefreshMode = (mode) =>
  request('/market/screener/refresh-mode', { method: 'PUT', body: JSON.stringify({ mode }) });
