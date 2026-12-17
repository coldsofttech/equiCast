import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { listPieHoldings } from '../../../api/accounts/index.js';
import config from '../../../config/config.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';
import { useRefreshTick } from '../../../hooks/useRefreshTick.js';
import { settled } from '../utils/settlePrices.js';
import { awaitsPrice } from '../utils/sortHoldings.js';

const MAX_RETRIES = config.polling.pricesMaxRetries;

/**
 * @typedef {import('../pages/PieDetail/PieDetail.jsx').PieHolding} PieHolding
 * @typedef {{ key: string, holdings: PieHolding[], loaded: boolean,
 *   error: string, gaveUp: boolean }} LoadState
 */

/** @param {string} key @returns {LoadState} */
const blank = (key) => ({ key, holdings: [], loaded: false, error: '', gaveUp: false });

/**
 * Loads a pie's priced holdings, and asks again while a price is unknown (every few seconds), on
 * each tick of the Live price refresh setting, on the page's refresh signal, and when `version`
 * changes. One request runs at a time; a change that arrives meanwhile is fetched straight after.
 * After a number of answers that still lack a price it stops asking every few seconds and marks
 * such holdings `noPrice`; a later refresh asks again. A refresh that fails keeps what is shown;
 * only a load with nothing to show reports the error, and the next refresh tries again.
 *
 * @param {number} accountId
 * @param {number} pieId
 * @param {number} version Goes up when the holdings change, to load them again.
 * @param {number} minutes The Live price refresh setting.
 */
export function usePieLoad(accountId, pieId, version, minutes) {
  const key = `${accountId}/${pieId}`;
  const [state, setState] = useState(() => blank(key));
  // An answer kept for another pie is stale, so it counts as still loading.
  const raw = state.key === key ? state : blank(key);
  const shown = useMemo(() => settled({ ...raw, account: null, pies: [] }), [raw]);
  const tick = useRefreshTick(
    minutes,
    !raw.gaveUp && (!raw.loaded || raw.holdings.some(awaitsPrice)),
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
      listPieHoldings(accountId, pieId)
        .then((items) => {
          if (keyRef.current !== asked) return;
          const waiting = items.some(awaitsPrice);
          tries.current = waiting ? tries.current + 1 : 0;
          setState({
            key: asked,
            holdings: items,
            loaded: true,
            error: '',
            gaveUp: tries.current >= MAX_RETRIES,
          });
        })
        .catch((err) => {
          if (keyRef.current !== asked) return;
          setState((was) =>
            was.key === asked && was.loaded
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
  // page's refresh signal is one too, and lets the pie try again for a price it gave up on.
  useEffect(() => {
    runRef.current(false);
  }, [tick]);
  const refresh = useRefreshSignal();
  useEffect(() => {
    tries.current = 0;
    runRef.current(false);
  }, [refresh]);

  const setHoldings = useCallback(
    (/** @type {PieHolding[]} */ holdings) => setState((was) => ({ ...was, holdings })),
    [],
  );
  return {
    holdings: shown.holdings,
    loaded: shown.loaded,
    loadError: shown.error,
    tick,
    setHoldings,
  };
}
