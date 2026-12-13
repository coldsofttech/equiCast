import { useCallback, useEffect, useState } from 'react';
import { getBuiltInCount, listBuiltInWatchlists } from '../../../api/watchlists/index.js';

/**
 * @typedef {{ key: string, item_count: number | null, limit: number | null,
 *   pro_locked?: boolean }} BuiltIn
 */

/**
 * The built-in lists, with their counts filled in one at a time after they show. The page works
 * without them, so a failure only leaves them out.
 */
export function useBuiltIns() {
  const [builtIns, setBuiltIns] = useState(/** @type {BuiltIn[]} */ ([]));

  const setCount = useCallback((/** @type {string} */ key, /** @type {number} */ count) => {
    setBuiltIns((found) =>
      found.map((one) => (one.key === key ? { ...one, item_count: count } : one)),
    );
  }, []);

  useEffect(() => {
    let current = true;
    const load = async () => {
      const found = await listBuiltInWatchlists();
      if (!current || !found) return;
      setBuiltIns(found);
      for (const { key } of found.filter((one) => one.item_count === null && !one.pro_locked)) {
        const counted = await getBuiltInCount(key).catch(() => null);
        if (!current) return;
        // The open list may have counted itself meanwhile; its rows are the better figure.
        if (counted) {
          setBuiltIns((now) =>
            now.map((one) =>
              one.key === key && one.item_count === null
                ? { ...one, item_count: counted.item_count }
                : one,
            ),
          );
        }
      }
    };
    load().catch(() => {});
    return () => {
      current = false;
    };
  }, []);

  return { builtIns, setCount };
}
