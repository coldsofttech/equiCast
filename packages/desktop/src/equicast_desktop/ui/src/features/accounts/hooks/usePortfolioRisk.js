import { useCallback, useEffect, useState } from 'react';
import { getAccountRisk, getPieRisk } from '../../../api/accounts/index.js';
import config from '../../../config/config.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';

const RETRY_MS = config.polling.pricesRetryMs;
const MAX_RETRIES = config.polling.pricesMaxRetries;

/** @typedef {import('../../../api/accounts/risk.js').PortfolioRisk} PortfolioRisk */

/**
 * Loads the risk of a pie, or of an account when no pie is given, and asks again every few seconds
 * for a limited time while it is not rated or the request fails, because the market data may still
 * be arriving. It reports a failure only once the tries run out, and the page's refresh signal asks
 * again, quietly, keeping the last rating if that fails.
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
  const refresh = useRefreshSignal();
  const load = useCallback(
    () => (pieId ? getPieRisk(accountId, pieId) : getAccountRisk(accountId)),
    [accountId, pieId],
  );

  useEffect(() => {
    if (refreshKey == null) return undefined;
    let current = true;
    let timer = 0;
    let tries = 0;
    const run = () =>
      load()
        .then((data) => {
          if (!current) return;
          setState({ id, data, failed: false });
          tries += 1;
          if (data.level == null && tries < MAX_RETRIES) timer = window.setTimeout(run, RETRY_MS);
        })
        .catch(() => {
          if (!current) return;
          tries += 1;
          if (tries < MAX_RETRIES) timer = window.setTimeout(run, RETRY_MS);
          else {
            setState((was) => (was.id === id && was.data ? was : { id, data: null, failed: true }));
          }
        });
    run();
    return () => {
      current = false;
      window.clearTimeout(timer);
    };
  }, [load, id, refreshKey, refresh]);

  // An answer for another pie or account is stale, so it counts as still loading.
  return state.id === id ? state : { data: null, failed: false };
}
