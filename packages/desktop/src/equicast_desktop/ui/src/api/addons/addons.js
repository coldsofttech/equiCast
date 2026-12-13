import config from '../../config/config.json';
import { apiUrl, request } from '../core/api.js';

/**
 * @typedef {object} AddonUi
 * @property {string} name
 * @property {string} script
 * @property {string | null} style
 * @property {string[]} slots
 */

/** @returns {Promise<{items: AddonUi[]}>} The licensed add-ons that bring a screen. */
export const listAddonUis = () => request(config.addons.uiPath);

/**
 * The address of a file of an add-on's screen.
 * @param {string} name
 * @param {string} path
 */
export const addonFileUrl = (name, path) => apiUrl(`${config.addons.uiPath}/${name}/${path}`);
