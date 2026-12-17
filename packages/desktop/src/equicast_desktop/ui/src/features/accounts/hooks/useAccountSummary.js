import { useEffect, useRef, useState } from 'react';
import { getAccountSummary } from '../../../api/accounts/index.js';

/**
 * The account's realised profit and today's change, fetched again whenever `tick` goes up.
 * One request runs at a time, so a slow answer is applied rather than cancelled by the next tick.
 *
 * @param {number} accountId
 * @param {number} tick
 * @returns {import('./usePieSummary.js').PieSummary | null} Null until the first answer; the last
 *   answer is kept if a refresh fails.
 */
export function useAccountSummary(accountId, tick) {
  const [summary, setSummary] = useState(
    /** @type {import('./usePieSummary.js').PieSummary | null} */ (null),
  );
  const accountRef = useRef(accountId);
  const busyFor = useRef(/** @type {number | null} */ (null));
  useEffect(() => {
    accountRef.current = accountId;
    if (busyFor.current === accountId) return;
    busyFor.current = accountId;
    const asked = accountId;
    getAccountSummary(asked)
      .then((found) => {
        if (accountRef.current === asked) setSummary({ ...found, updated: new Date() });
      })
      .catch(() => undefined)
      .finally(() => {
        if (busyFor.current === asked) busyFor.current = null;
      });
  }, [accountId, tick]);
  return summary;
}
