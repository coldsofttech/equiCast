// Calls to the license endpoints.
import { request } from '../core/api.js';

const listeners = new Set();

/**
 * Hears of a key being added or removed.
 * @param {(license: { type?: 'trial' | 'pro' | null }) => void} listener
 * @returns {() => void} Stops listening.
 */
export function onLicenseChange(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Passes the license that is now in use to the listeners. */
function changed(license) {
  listeners.forEach((listener) => listener(license));
  return license;
}

/** The installed add-ons and what the license unlocks. */
export const getLicense = () => request('/license');

/** @param {string} key A Trial or Pro license key. */
export const setLicense = (key) =>
  request('/license', { method: 'PUT', body: JSON.stringify({ key }) }).then(changed);

export const removeLicense = () => request('/license', { method: 'DELETE' }).then(changed);

/** @param {'trial' | 'pro'} type The kind of license to ask for. */
export const requestLicense = (type) =>
  request('/license/request', { method: 'POST', body: JSON.stringify({ type }) });
