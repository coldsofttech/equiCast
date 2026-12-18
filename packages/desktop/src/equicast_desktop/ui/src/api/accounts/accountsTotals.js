import { request } from '../core/api.js';

/**
 * What every account is worth together (value, cost, profit or loss), from stored prices,
 * however many pages the account list has.
 */
export const getAccountsTotals = () => request('/users/me/accounts/totals');
