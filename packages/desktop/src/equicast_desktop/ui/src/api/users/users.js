// Calls to a user: deleting it, and its recovery answers, profile, password and settings.
import { remember, request } from '../core/api.js';

/** @param {number} id The question picked in each set, or an empty list. */
export const getRecovery = (id) => request(`/users/${id}/recovery`);

/**
 * @param {number} id
 * @param {{question: number, answer: string}[]} recovery
 */
export const setRecovery = (id, recovery) =>
  request(`/users/${id}/recovery`, {
    method: 'PUT',
    body: JSON.stringify({ recovery }),
  });

/**
 * @param {number} id
 * @param {{username: string, first_name: string, last_name: string, picture: string | null}} profile
 */
export const updateProfile = (id, profile) =>
  request(`/users/${id}/profile`, {
    method: 'PUT',
    body: JSON.stringify(profile),
  });

/**
 * @param {number} id
 * @param {string} currentPassword
 * @param {string} newPassword
 */
export const changePassword = (id, currentPassword, newPassword) =>
  request(`/users/${id}/password`, {
    method: 'PUT',
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  });

/**
 * @param {number} id
 * @param {string} password
 */
export const deleteAccount = (id, password) =>
  request(`/users/${id}`, {
    method: 'DELETE',
    body: JSON.stringify({ password }),
  });

/**
 * @param {number} id
 * @param {{currency: string, transaction_type: string, tax_residency: string, income_tax_band: string, news_days: number, market_provider: string, live_refresh_minutes?: number, default_period?: string, screener_show_all?: boolean}} settings
 */
export const updateSettings = (id, settings) =>
  request(`/users/${id}/settings`, {
    method: 'PUT',
    body: JSON.stringify(settings),
  }).then(remember);
