// Calls to the settings endpoints.
import { request } from '../core/api.js';

/** The currencies (code, name and symbol) an account can choose. */
export const settingsOptions = () => request('/settings/options');

/** Deletes the market and Screener data kept on this computer. */
export const resetCache = () => request('/market/cache', { method: 'DELETE' });
