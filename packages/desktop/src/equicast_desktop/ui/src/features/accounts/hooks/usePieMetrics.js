import { useCallback } from 'react';
import { getPieMetrics } from '../../../api/accounts/index.js';
import { usePricedFetch } from './usePricedFetch.js';

/**
 * Loads a pie's headline figures, which the page's figures and its sticky header both show, and
 * loads them again whenever the page's `version` changes.
 *
 * @param {number} accountId
 * @param {number} pieId
 * @param {number} version Changes whenever the page loads its data again.
 * @returns {import('./usePricedFetch.js').PricedState<any>}
 */
export function usePieMetrics(accountId, pieId, version) {
  // A new function for each version is what makes the figures load again.
  const load = useCallback(
    (/** @type {number} */ id) => getPieMetrics(accountId, id),
    // eslint-disable-next-line react-hooks/exhaustive-deps -- a new `version` loads them again
    [accountId, version],
  );
  return usePricedFetch(pieId, load);
}
