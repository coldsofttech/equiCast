import { useCallback, useEffect, useState } from 'react';
import { listGoals } from '../api/goals/index.js';
import config from '../config/config.json';
import { useRefreshTick } from './useRefreshTick.js';

/**
 * The user's goals with their progress, read again on each live price refresh and by `reload`.
 *
 * @param {number} [refreshMinutes]
 */
export function useGoals(refreshMinutes = config.goals.refreshMinutes) {
  const [goals, setGoals] = useState(
    /** @type {import('../utils/goals.js').Goal[] | null} */ (null),
  );
  const [error, setError] = useState('');
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((current) => current + 1), []);
  const waiting = goals?.some((goal) => goal.unpriced_count > 0) ?? false;
  const tick = useRefreshTick(refreshMinutes, waiting);

  useEffect(() => {
    let current = true;
    listGoals()
      .then((found) => {
        if (!current) return;
        setGoals(Array.isArray(found) ? found : []);
        setError('');
      })
      .catch((err) => {
        if (current) setError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      current = false;
    };
  }, [version, tick]);

  return { goals, error, reload };
}
