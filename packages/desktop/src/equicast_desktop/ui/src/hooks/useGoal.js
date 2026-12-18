import { useCallback, useEffect, useState } from 'react';
import { getGoal } from '../api/goals/index.js';
import config from '../config/config.js';
import { useRefreshTick } from './useRefreshTick.js';

/**
 * One goal with its progress, read again on each live price refresh and by `reload`.
 *
 * @param {string | undefined} goalId
 * @param {number} [refreshMinutes]
 */
export function useGoal(goalId, refreshMinutes = config.goals.refreshMinutes) {
  const [goal, setGoal] = useState(/** @type {import('../utils/goals.js').Goal | null} */ (null));
  const [error, setError] = useState('');
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((current) => current + 1), []);
  const tick = useRefreshTick(refreshMinutes, (goal?.unpriced_count ?? 0) > 0);

  useEffect(() => {
    let current = true;
    getGoal(goalId)
      .then((found) => {
        if (!current) return;
        setGoal(found);
        setError('');
      })
      .catch((err) => {
        if (current) setError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      current = false;
    };
  }, [goalId, version, tick]);

  return { goal, error, reload };
}
