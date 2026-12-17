// Calls to the icons of an account's holdings.
import { request } from '../core/api.js';

/**
 * The icon link of each direct holding, read from the stored market data; null where none is
 * stored yet.
 * @param {number} accountId
 * @returns {Promise<{ icons: Record<string, string | null> }>} By upper-case ticker.
 */
export const getHoldingIcons = (accountId) =>
  request(`/users/me/accounts/${accountId}/holding-icons`);
