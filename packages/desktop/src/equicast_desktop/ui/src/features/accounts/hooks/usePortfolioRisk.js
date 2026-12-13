import { useCallback, useEffect, useState } from 'react';
import { getAccountRisk, getPieRisk } from '../../../api/accounts/index.js';

/** @typedef {import('../../../api/accounts/risk.js').PortfolioRisk} PortfolioRisk */

/**
 * Loads the risk of a pie, or of an account when no pie is given.
 * @param {number} accountId
 * @param {number | undefined} pieId
 * @param {unknown} refreshKey A new value loads the risk again; null loads nothing.
 * @returns {{data: PortfolioRisk | null, failed: boolean}} Both empty while first loading.
 */
export function usePortfolioRisk(accountId, pieId, refreshKey) {
  const id = `${accountId}/${pieId ?? ''}`;
  const [state, setState] = useState(
    /** @type {{id: string, data: PortfolioRisk | null, failed: boolean}} */ ({
      id,
      data: null,
      failed: false,
    }),
  );
  const load = useCallback(
    () => (pieId ? getPieRisk(accountId, pieId) : getAccountRisk(accountId)),
    [accountId, pieId],
  );

  useEffect(() => {
    if (refreshKey == null) return undefined;
    let current = true;
    load()
      .then((data) => current && setState({ id, data, failed: false }))
      .catch(() => current && setState({ id, data: null, failed: true }));
    return () => {
      current = false;
    };
  }, [load, id, refreshKey]);

  // An answer for another pie or account is stale, so it counts as still loading.
  return state.id === id ? state : { data: null, failed: false };
}
