// Calls to a user's ticker mappings: the market symbol chosen for a broker's ticker.
import { request } from '../core/api.js';

/**
 * The user's mappings, optionally only those whose ticker, ISIN or symbol has `query`.
 * @param {string} [query]
 */
export const listTickerMappings = (query = '') =>
  request(`/users/me/ticker-mappings${query ? `?q=${encodeURIComponent(query)}` : ''}`);

/**
 * Point a mapping at another symbol. Holdings already imported are not changed.
 * @param {number} mappingId
 * @param {string} symbol
 */
export const updateTickerMapping = (mappingId, symbol) =>
  request(`/users/me/ticker-mappings/${mappingId}`, {
    method: 'PUT',
    body: JSON.stringify({ symbol }),
  });

/**
 * Forget a mapping. Holdings already imported are not changed.
 * @param {number} mappingId
 */
export const deleteTickerMapping = (mappingId) =>
  request(`/users/me/ticker-mappings/${mappingId}`, { method: 'DELETE' });
