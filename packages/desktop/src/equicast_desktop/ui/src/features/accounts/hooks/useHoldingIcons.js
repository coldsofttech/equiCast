import { useEffect, useState } from 'react';
import { getHoldingIcons } from '../../../api/accounts/index.js';
import config from '../../../config/config.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';

const RETRY_MS = config.polling.pricesRetryMs;
const MAX_RETRIES = config.polling.pricesMaxRetries;
/** @type {Record<string, string>} */
const NONE = {};

/**
 * The icon link of each holding, loaded in the background once the holdings are known, from the
 * stored market data only. A holding whose icon is not stored yet is asked about again every few
 * seconds for a short while, as the market update stores it, and then at the page's next refresh.
 * A failed call keeps what is shown.
 *
 * @param {number} accountId
 * @param {{ ticker: string }[]} holdings
 * @returns {Record<string, string>} Links by upper-case ticker, for the holdings that have one.
 */
export function useHoldingIcons(accountId, holdings) {
  const [state, setState] = useState({ id: accountId, icons: NONE });
  const refresh = useRefreshSignal();
  const key = holdings
    .map((holding) => holding.ticker.toUpperCase())
    .sort()
    .join(',');

  useEffect(() => {
    if (!key) return undefined;
    let current = true;
    let timer = 0;
    let tries = 0;
    const run = () =>
      getHoldingIcons(accountId)
        .then(({ icons }) => {
          if (!current) return;
          const found = Object.fromEntries(Object.entries(icons).filter(([, link]) => link));
          setState({ id: accountId, icons: found });
          tries += 1;
          const missing = Object.keys(icons).length > Object.keys(found).length;
          if (missing && tries < MAX_RETRIES) timer = window.setTimeout(run, RETRY_MS);
        })
        .catch(() => undefined);
    run();
    return () => {
      current = false;
      window.clearTimeout(timer);
    };
  }, [accountId, key, refresh]);

  // Icons kept for another account are not shown.
  return state.id === accountId ? state.icons : NONE;
}
