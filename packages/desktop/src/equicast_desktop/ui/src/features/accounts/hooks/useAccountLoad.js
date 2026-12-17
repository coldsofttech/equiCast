import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { getAccount } from '../../../api/accounts/index.js';
import config from '../../../config/config.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';
import { useRefreshTick } from '../../../hooks/useRefreshTick.js';
import { settled } from '../utils/settlePrices.js';
import { awaitsPrice } from '../utils/sortHoldings.js';

const MAX_RETRIES = config.polling.pricesMaxRetries;

/**
 * @typedef {import('../pages/AccountDetail/AccountDetail.jsx').Account} Account
 * @typedef {import('../pages/AccountDetail/AccountDetail.jsx').Holding} Holding
 * @typedef {import('../pages/AccountDetail/AccountDetail.jsx').Pie} Pie
 * @typedef {{ key: string, account: Account | null, holdings: Holding[], pies: Pie[],
 *   error: string, gaveUp: boolean }} LoadState
 */

/** @param {string} key @returns {LoadState} */
const blank = (key) => ({ key, account: null, holdings: [], pies: [], error: '', gaveUp: false });

/**
 * Loads an account with its holdings and pies, and asks again while a price is unknown (every few
 * seconds) or when `version` changes. Only one request is in flight at a time, so a slow answer is
 * never cancelled or piled up behind by the next tick (a tick during a request is skipped); a
 * change of account or version that arrives meanwhile is fetched straight after. After a number of
 * answers that still lack a price it stops asking every few seconds: a holding with no price is
 * marked `noPrice`, and no longer holds the account's profit or loss back. A later refresh asks
 * again.
 *
 * @param {number} accountId
 * @param {number} userId
 * @param {number} version Goes up when the holdings change, to load them again.
 * @param {number} minutes The Live price refresh setting.
 */
export function useAccountLoad(accountId, userId, version, minutes) {
  const key = `${userId}/${accountId}`;
  const [state, setState] = useState(() => blank(key));
  // An answer kept for another account is stale, so it counts as still loading.
  const raw = state.key === key ? state : blank(key);
  const shown = useMemo(() => settled(raw), [raw]);
  const tick = useRefreshTick(
    minutes,
    !raw.gaveUp &&
      (!raw.account || raw.account.unpriced_count > 0 || raw.holdings.some(awaitsPrice)),
  );

  const keyRef = useRef(key);
  const busy = useRef(false);
  const again = useRef(false);
  const tries = useRef(0);
  const runRef = useRef(/** @type {(queue: boolean) => void} */ (() => {}));
  // Kept in a ref, set after each render, so the effects below always call the latest one.
  useEffect(() => {
    runRef.current = (queue) => {
      if (busy.current) {
        if (queue) again.current = true;
        return;
      }
      busy.current = true;
      const asked = key;
      getAccount(accountId)
        .then((item) => {
          if (keyRef.current !== asked) return;
          const waiting = item.unpriced_count > 0 || item.holdings.some(awaitsPrice);
          tries.current = waiting ? tries.current + 1 : 0;
          setState({
            key: asked,
            account: item,
            holdings: item.holdings,
            pies: item.pies,
            error: '',
            gaveUp: tries.current >= MAX_RETRIES,
          });
        })
        .catch((err) => {
          if (keyRef.current !== asked) return;
          // A refresh that fails keeps what is shown; only the first load reports the error.
          setState((was) =>
            was.key === asked && was.account
              ? was
              : { ...blank(asked), error: err instanceof Error ? err.message : String(err) },
          );
        })
        .finally(() => {
          busy.current = false;
          if (again.current) {
            again.current = false;
            runRef.current(false);
          }
        });
    };
  });

  useEffect(() => {
    keyRef.current = key;
    tries.current = 0;
    runRef.current(true);
  }, [key, version]);
  // A tick is only a reminder to look again, so it is dropped while a request is on its way. The
  // page's refresh signal is one too, and lets the account try again for a price it gave up on.
  useEffect(() => {
    runRef.current(false);
  }, [tick]);
  const refresh = useRefreshSignal();
  useEffect(() => {
    tries.current = 0;
    runRef.current(false);
  }, [refresh]);

  /** @param {'account' | 'holdings' | 'pies'} field */
  const setter = useCallback(
    (field) => (/** @type {unknown} */ next) =>
      setState((was) => ({
        ...was,
        // `field` is one of three fixed keys, never user input.
        // eslint-disable-next-line security/detect-object-injection
        [field]: typeof next === 'function' ? next(was[field]) : next,
      })),
    [],
  );
  return {
    account: shown.account,
    holdings: shown.holdings,
    pies: shown.pies,
    loadError: shown.error,
    tick,
    setAccount: setter('account'),
    setHoldings: setter('holdings'),
    setPies: setter('pies'),
  };
}
