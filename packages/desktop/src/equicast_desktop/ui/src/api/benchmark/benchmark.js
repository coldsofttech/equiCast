import config from '../../config/config.json';
import { request } from '../core/api.js';

/** @returns {Promise<{available: boolean}>} Whether index comparison is unlocked. */
export const getBenchmarkStatus = () => request(config.benchmark.path);

/**
 * An index's daily history, for comparing a holding, pie or account with it.
 * @param {string} symbol
 */
export const getBenchmarkHistory = (symbol) =>
  request(`${config.benchmark.path}/${encodeURIComponent(symbol)}/history`);
