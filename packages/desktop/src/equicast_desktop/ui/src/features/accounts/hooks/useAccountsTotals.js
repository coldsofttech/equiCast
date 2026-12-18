import { useEffect, useState } from 'react';
import { getAccountsTotals } from '../../../api/accounts/index.js';

/**
 * @typedef {{ value: number, profit: number, profit_pct: number, unpriced_count: number }} Totals
 */

/**
 * The value and profit or loss of all the user's accounts together.
 *
 * @param {number} refreshKey Fetches the totals again whenever it changes.
 * @returns {Totals | null} Null until the first answer arrives, or when it fails.
 */
export function useAccountsTotals(refreshKey) {
  const [totals, setTotals] = useState(/** @type {Totals | null} */ (null));

  useEffect(() => {
    let active = true;
    getAccountsTotals()
      .then((result) => {
        if (active) setTotals(result);
      })
      .catch(() => {
        // The bar only repeats figures the list shows, so a failure just leaves it without them.
      });
    return () => {
      active = false;
    };
  }, [refreshKey]);

  return totals;
}
