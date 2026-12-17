import { useEffect, useState } from 'react';
import config from '../../../config/config.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';

const RETRY_MS = config.polling.pricesRetryMs;
const MAX_RETRIES = config.polling.pricesMaxRetries;

/**
 * @template T
 * @typedef {{ data: T | null, error: string, gaveUp: boolean }} PricedState
 */

/**
 * Loads figures that come from stored prices, and asks again every few seconds while some price is
 * still unknown (`unpriced_count` above zero), because the prices are fetched in the background.
 * After a number of answers that still lack a price it stops and reports `gaveUp`, so a holding
 * that never gets a price does not keep the page loading. The page's refresh signal asks again,
 * quietly, whatever happened before. A refresh that fails keeps what is shown.
 *
 * @template {{ unpriced_count: number }} T
 * @param {number} accountId
 * @param {(accountId: number) => Promise<T>} load Must be a stable function.
 * @returns {PricedState<T>}
 */
export function usePricedFetch(accountId, load) {
  const [state, setState] = useState({ id: accountId, data: null, error: '', gaveUp: false });
  const refresh = useRefreshSignal();
  useEffect(() => {
    let alive = true;
    let timer = 0;
    let tries = 0;
    const run = () =>
      load(accountId)
        .then((data) => {
          if (!alive) return;
          tries = data.unpriced_count > 0 ? tries + 1 : 0;
          const gaveUp = tries >= MAX_RETRIES;
          setState({ id: accountId, data, error: '', gaveUp });
          if (data.unpriced_count > 0 && !gaveUp) timer = window.setTimeout(run, RETRY_MS);
        })
        .catch((err) => {
          if (!alive) return;
          setState((was) =>
            was.id === accountId && was.data
              ? was
              : {
                  id: accountId,
                  data: null,
                  error: err instanceof Error ? err.message : String(err),
                  gaveUp: false,
                },
          );
        });
    run();
    return () => {
      alive = false;
      window.clearTimeout(timer);
    };
  }, [accountId, load, refresh]);
  // An answer kept for another account is stale, so it counts as still loading.
  return state.id === accountId ? state : { data: null, error: '', gaveUp: false };
}
