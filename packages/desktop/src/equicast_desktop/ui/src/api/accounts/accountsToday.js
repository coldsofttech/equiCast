import { request } from '../core/api.js';

/**
 * Every account, valued, with its change since the previous close (`today_change`, `today_pct`).
 * Slower than `listAccounts`, so ask for it only when the change is needed.
 */
export const listAccountsWithToday = () => request('/users/me/accounts?include=today');
