// Calls to the market data sync: prices, history and instrument data shared by every user.
import { request } from '../core/api.js';

/** Whether market data is being fetched, how far along, and when it last finished. */
export const getMarketSyncStatus = () => request('/market/sync/status');

/** Starts fetching whatever market data is due; resolves once it has been accepted. */
export const refreshMarketData = () => request('/market/sync/refresh', { method: 'POST' });

/** @param {number} minutes How often the latest prices are fetched again, for everyone on this computer. */
export const setMarketSyncRefreshMinutes = (minutes) =>
  request('/market/sync/refresh-minutes', { method: 'PUT', body: JSON.stringify({ minutes }) });

/** @param {number} threads How many requests to the data vendor run at once; 0 is one after another. */
export const setMarketSyncThreads = (threads) =>
  request('/market/sync/threads', { method: 'PUT', body: JSON.stringify({ threads }) });

/** Tells the sync a search is open, so it makes way for it for a few seconds. */
export const holdMarketSyncForSearch = () =>
  request('/market/sync/search-active', { method: 'POST' });
