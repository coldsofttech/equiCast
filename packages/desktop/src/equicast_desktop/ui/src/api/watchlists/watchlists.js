// Calls to the watchlists: the lists, the symbols in them and their latest figures.
import { request } from '../core/api.js';

const BASE = '/users/me/watchlists';

/** @param {string} method @param {unknown} [body] */
const send = (method, body) => ({
  method,
  ...(body === undefined ? {} : { body: JSON.stringify(body) }),
});

export const listWatchlists = () => request(BASE);

/** @param {{ name: string, description?: string }} details */
export const createWatchlist = (details) => request(BASE, send('POST', details));

/** @param {number} id @param {{ name?: string, description?: string }} changes */
export const updateWatchlist = (id, changes) => request(`${BASE}/${id}`, send('PATCH', changes));

/** Deletes the list with whatever is in it, so ask the user first. @param {number} id */
export const deleteWatchlist = (id) => request(`${BASE}/${id}?confirm=true`, send('DELETE'));

/** @param {number} id */
export const setDefaultWatchlist = (id) => request(`${BASE}/${id}/default`, send('PUT'));

/** @param {number} id @param {boolean} pinned */
export const setWatchlistPinned = (id, pinned) =>
  request(`${BASE}/${id}/pin`, send(pinned ? 'PUT' : 'DELETE'));

/** @param {number} id */
export const getWatchlistItems = (id) => request(`${BASE}/${id}/items`);

/** @param {number} id */
export const getWatchlistQuotes = (id) => request(`${BASE}/${id}/quotes`);

/** @param {number} id @param {string[]} symbols */
export const removeWatchlistItems = (id, symbols) =>
  request(`${BASE}/${id}/items/remove`, send('POST', { symbols }));

/** @param {number} id @param {string} symbol @param {string} note */
export const setWatchlistNote = (id, symbol, note) =>
  request(`${BASE}/${id}/items/${encodeURIComponent(symbol)}`, send('PATCH', { note }));

/**
 * Adds a symbol to one list; the reply's entry for the list names it in
 * `symbols` if the list already had it.
 * @param {number} id
 * @param {string} symbol
 */
export const addWatchlistItem = (id, symbol) =>
  request(`${BASE}/items`, send('POST', { symbols: [symbol], watchlist_ids: [id] }));

/** The ids of the lists holding each watched symbol. */
export const getWatchlistMemberships = () => request(`${BASE}/memberships`);

/** Adds a symbol to the default list. @param {string} symbol */
export const addToDefaultWatchlist = (symbol) =>
  request(`${BASE}/items`, send('POST', { symbols: [symbol] }));

/** Places the lists in this order, which must name each one once. @param {number[]} ids */
export const reorderWatchlists = (ids) => request(`${BASE}/order`, send('PUT', { ids }));

/** Places a list's symbols in this order. @param {number} id @param {string[]} symbols */
export const reorderWatchlistItems = (id, symbols) =>
  request(`${BASE}/${id}/items/order`, send('PUT', { symbols }));

/** The lists equiCast makes itself, with how many securities each holds. */
export const listBuiltInWatchlists = () => request(`${BASE}/built-in`);

/** @param {string} key A built-in list's key. */
export const getBuiltInCount = (key) => request(`${BASE}/built-in/${key}/count`);

/** @param {string} source A list's key, with any options, such as "winners?period=1w". */
export const getBuiltInQuotes = (source) => {
  const [key, query] = source.split('?');
  return request(`${BASE}/built-in/${key}/quotes${query ? `?${query}` : ''}`);
};
