import { useCallback } from 'react';
import { getAccountMetrics } from '../../../api/accounts/index.js';
import { usePricedFetch } from './usePricedFetch.js';

/**
 * Loads an account's headline figures, which the page's figures and its sticky header both show,
 * and loads them again whenever the page's `version` changes.
 *
 * @param {number} accountId
 * @param {number} version Changes whenever the page loads its data again.
 * @returns {import('./usePricedFetch.js').PricedState<any>}
 */
export function useAccountMetrics(accountId, version) {
  // A new function for each version is what makes the figures load again.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const load = useCallback((/** @type {number} */ id) => getAccountMetrics(id), [version]);
  return usePricedFetch(accountId, load);
}
