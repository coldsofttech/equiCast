// Calls to a user's ISINs.
import { request } from '../core/api.js';

/**
 * The ISIN of a security: the user's own, the community's or the vendor's.
 * @param {number} userId
 * @param {string} symbol A ticker.
 * @param {{exchange?: string, name?: string, instrument_type?: string}} [instrument]
 */
export const getIsin = (userId, symbol, instrument = {}) => {
  const query = new URLSearchParams(
    Object.entries(instrument).filter(([, value]) => value),
  ).toString();
  return request(
    `/users/${userId}/isin/${encodeURIComponent(symbol)}${query ? `?${query}` : ''}`,
  );
};

/**
 * Stores the user's own ISIN. With `report`, the answer carries a link to a prefilled GitHub issue
 * suggesting it to the community.
 * @param {number} userId
 * @param {string} symbol A ticker.
 * @param {string} exchange
 * @param {string} isin
 * @param {{report?: boolean, name?: string, instrument_type?: string}} [options]
 */
export const setIsin = (userId, symbol, exchange, isin, options = {}) =>
  request(`/users/${userId}/isin/${encodeURIComponent(symbol)}`, {
    method: 'PUT',
    body: JSON.stringify({ isin, exchange, ...options }),
  });

/**
 * @param {number} userId
 * @param {string} symbol A ticker.
 * @param {string} exchange
 */
export const clearIsin = (userId, symbol, exchange) =>
  request(
    `/users/${userId}/isin/${encodeURIComponent(symbol)}?exchange=${encodeURIComponent(exchange)}`,
    { method: 'DELETE' },
  );

/** Fetches the community's ISIN list again; resolves to whether a newer one was stored. */
export const refreshCommunityIsins = () =>
  request('/isin/community/refresh', { method: 'POST' });
