// Calls to a user: deleting it, and its recovery answers, profile, password and settings.
import { remember, request } from '../core/api.js';
import { endSession } from '../core/session.js';

/** The question picked in each set, or an empty list. */
export const getRecovery = () => request(`/users/me/recovery`);

/**
 * @param {{question: number, answer: string}[]} recovery
 */
export const setRecovery = (recovery) =>
  request(`/users/me/recovery`, {
    method: 'PUT',
    body: JSON.stringify({ recovery }),
  });

/**
 * @param {{username: string, first_name: string, last_name: string, picture: string | null}} profile
 */
export const updateProfile = (profile) =>
  request(`/users/me/profile`, {
    method: 'PUT',
    body: JSON.stringify(profile),
  }).then(remember);

/**
 * @param {string} currentPassword
 * @param {string} newPassword
 */
export const changePassword = (currentPassword, newPassword) =>
  request(`/users/me/password`, {
    method: 'PUT',
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  });

/**
 * @param {string} password
 */
export const deleteAccount = (password) =>
  request(`/users/me`, {
    method: 'DELETE',
    body: JSON.stringify({ password }),
  }).then(endSession);

/**
 * @param {{currency: string, transaction_type: string, tax_residency: string, income_tax_band: string, news_days: number, market_provider: string, live_refresh_minutes?: number, default_period?: string, screener_show_all?: boolean, risk_view?: string, page_size?: number, holding_card_style?: string, dashboard_accounts_sort?: string, dashboard_goals_sort?: string}} settings
 */
export const updateSettings = (settings) =>
  request(`/users/me/settings`, {
    method: 'PUT',
    body: JSON.stringify(settings),
  }).then(remember);
