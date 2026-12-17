import { useEffect, useState } from 'react';
import { getHoldingIcons, getPieHoldingIcons } from '../../../api/accounts/index.js';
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
 * @param {number} [pieId] Reads a pie's holdings instead of the account's direct ones.
 * @returns {Record<string, string>} Links by upper-case ticker, for the holdings that have one.
 */
export function useHoldingIcons(accountId, holdings, pieId) {
  const scope = `${accountId}/${pieId ?? ''}`;
  const [state, setState] = useState({ id: scope, icons: NONE });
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
      (pieId === undefined ? getHoldingIcons(accountId) : getPieHoldingIcons(accountId, pieId))
        .then(({ icons }) => {
          if (!current) return;
          const found = Object.fromEntries(Object.entries(icons).filter(([, link]) => link));
          setState({ id: scope, icons: found });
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
  }, [accountId, pieId, scope, key, refresh]);

  // Icons kept for another account or pie are not shown.
  return state.id === scope ? state.icons : NONE;
}
