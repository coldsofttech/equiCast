import { useCallback, useEffect, useRef, useState } from 'react';
import { getPieToday } from '../../../api/accounts/index.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';

/** @typedef {{ today_change: number | null, today_pct: number | null, updated: Date }} PieToday */

/**
 * The pie's change since the previous close, fetched again whenever `tick` or the page's refresh
 * signal goes up, and once more when the pie's holdings have loaded (`ready`), because the quotes
 * it reads are only warm by then. One request runs at a time; a request asked for meanwhile runs
 * straight after, and the last answer is kept if a refresh fails.
 *
 * @param {number} accountId
 * @param {number} pieId
 * @param {number} tick
 * @param {boolean} [ready] Whether the pie's holdings have loaded.
 * @returns {PieToday | null} Null until the first answer.
 */
export function usePieToday(accountId, pieId, tick, ready = true) {
  const [today, setToday] = useState(/** @type {PieToday | null} */ (null));
  const refresh = useRefreshSignal();
  const key = `${accountId}/${pieId}`;
  const keyRef = useRef(key);
  const busy = useRef(false);
  const queued = useRef(false);
  const run = useCallback(() => {
    if (busy.current) {
      queued.current = true;
      return;
    }
    const go = () => {
      busy.current = true;
      const asked = keyRef.current;
      getPieToday(accountId, pieId)
        .then(({ change, pct }) => {
          if (keyRef.current === asked) {
            setToday({ today_change: change, today_pct: pct, updated: new Date() });
          }
        })
        .catch(() => undefined)
        .finally(() => {
          busy.current = false;
          if (queued.current) {
            queued.current = false;
            go();
          }
        });
    };
    go();
  }, [accountId, pieId]);
  useEffect(() => {
    keyRef.current = key;
    run();
  }, [key, tick, refresh, ready, run]);
  return today;
}
