import { useEffect, useState } from 'react';
import { getPieSummary } from '../../../api/accounts/index.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';
import { usePieToday } from './usePieToday.js';

/**
 * @typedef {{ realised: number | null, today_change: number | null, today_pct: number | null,
 *   updated: Date }} PieSummary
 */

/**
 * The pie's realised profit and today's change, fetched again whenever `tick` goes up. Today's
 * change comes from its own quicker request, so it shows before the realised profit does.
 *
 * @param {number} accountId
 * @param {number} pieId
 * @param {number} tick
 * @returns {PieSummary | null} Null until the first answer; the last answer is kept if a refresh fails.
 */
export function usePieSummary(accountId, pieId, tick) {
  const today = usePieToday(accountId, pieId, tick);
  const refresh = useRefreshSignal();
  const [summary, setSummary] = useState(/** @type {PieSummary | null} */ (null));
  useEffect(() => {
    let current = true;
    getPieSummary(accountId, pieId)
      .then((found) => current && setSummary({ ...found, updated: new Date() }))
      .catch(() => undefined);
    return () => {
      current = false;
    };
  }, [accountId, pieId, tick, refresh]);
  return today ? { realised: null, ...summary, ...today } : summary;
}
