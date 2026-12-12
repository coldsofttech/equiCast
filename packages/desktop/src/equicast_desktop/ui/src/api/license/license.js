// Calls to the license endpoints.
import { request } from '../core/api.js';

/** The installed add-ons and what the license unlocks. */
export const getLicense = () => request('/license');

/** @param {string} key A Trial or Pro license key. */
export const setLicense = (key) =>
  request('/license', { method: 'PUT', body: JSON.stringify({ key }) });

export const removeLicense = () => request('/license', { method: 'DELETE' });

/** @param {'trial' | 'pro'} type The kind of license to ask for. */
export const requestLicense = (type) =>
  request('/license/request', { method: 'POST', body: JSON.stringify({ type }) });
