import { useEffect, useRef, useState } from 'react';
import { getAccountToday } from '../../../api/accounts/index.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';

/** @typedef {{ today_change: number | null, today_pct: number | null, updated: Date }} AccountToday */

/**
 * The account's change since the previous close, fetched again whenever `tick` or the page's
 * refresh signal goes up.
 * One request runs at a time, and the last answer is kept if a refresh fails.
 *
 * @param {number} accountId
 * @param {number} tick
 * @returns {AccountToday | null} Null until the first answer.
 */
export function useAccountToday(accountId, tick) {
  const [today, setToday] = useState(/** @type {AccountToday | null} */ (null));
  const refresh = useRefreshSignal();
  const accountRef = useRef(accountId);
  const busyFor = useRef(/** @type {number | null} */ (null));
  useEffect(() => {
    accountRef.current = accountId;
    if (busyFor.current === accountId) return;
    busyFor.current = accountId;
    const asked = accountId;
    getAccountToday(asked)
      .then(({ change, pct }) => {
        if (accountRef.current === asked) {
          setToday({ today_change: change, today_pct: pct, updated: new Date() });
        }
      })
      .catch(() => undefined)
      .finally(() => {
        if (busyFor.current === asked) busyFor.current = null;
      });
  }, [accountId, tick, refresh]);
  return today;
}
