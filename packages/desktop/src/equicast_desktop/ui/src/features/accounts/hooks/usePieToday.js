import { useEffect, useRef, useState } from 'react';
import { getPieToday } from '../../../api/accounts/index.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';

/** @typedef {{ today_change: number | null, today_pct: number | null, updated: Date }} PieToday */

/**
 * The pie's change since the previous close, fetched again whenever `tick` or the page's refresh
 * signal goes up. One request runs at a time, and the last answer is kept if a refresh fails.
 *
 * @param {number} accountId
 * @param {number} pieId
 * @param {number} tick
 * @returns {PieToday | null} Null until the first answer.
 */
export function usePieToday(accountId, pieId, tick) {
  const [today, setToday] = useState(/** @type {PieToday | null} */ (null));
  const refresh = useRefreshSignal();
  const key = `${accountId}/${pieId}`;
  const keyRef = useRef(key);
  const busyFor = useRef(/** @type {string | null} */ (null));
  useEffect(() => {
    keyRef.current = key;
    if (busyFor.current === key) return;
    busyFor.current = key;
    getPieToday(accountId, pieId)
      .then(({ change, pct }) => {
        if (keyRef.current === key) {
          setToday({ today_change: change, today_pct: pct, updated: new Date() });
        }
      })
      .catch(() => undefined)
      .finally(() => {
        if (busyFor.current === key) busyFor.current = null;
      });
  }, [accountId, pieId, key, tick, refresh]);
  return today;
}
