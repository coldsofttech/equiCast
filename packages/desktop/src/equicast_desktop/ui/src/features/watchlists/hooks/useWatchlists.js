import { useCallback, useEffect, useState } from 'react';
import { listWatchlists } from '../../../api/watchlists/index.js';

/** @typedef {{ id: number, name: string, description: string, icon: string | null, is_default: boolean,
 *   pinned: boolean, item_count: number }} Watchlist */

/** The user's watchlists, with `reload` to read them again after a change. */
export function useWatchlists() {
  const [lists, setLists] = useState(/** @type {Watchlist[] | null} */ (null));
  const [error, setError] = useState('');
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((current) => current + 1), []);

  useEffect(() => {
    let current = true;
    listWatchlists()
      .then((found) => {
        if (!current) return;
        setLists(found);
        setError('');
      })
      .catch((err) => {
        if (current) setError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      current = false;
    };
  }, [version]);

  return { lists, error, reload };
}
