import { useEffect } from 'react';
import { holdMarketSyncForSearch } from '../api/market-sync';
import config from '../config/config.js';

const HOLD_MS = config.polling.searchHoldMs;

/**
 * While a search is open, tells the market sync to make way for it, and keeps telling it. A
 * failed call is ignored: the search still works, only slower while the sync runs.
 * @param {boolean} active Whether a search is open.
 */
export function useSearchHold(active) {
  useEffect(() => {
    if (!active) return undefined;
    const tell = () => holdMarketSyncForSearch().catch(() => {});
    tell();
    const timer = setInterval(tell, HOLD_MS);
    return () => clearInterval(timer);
  }, [active]);
}
