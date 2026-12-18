import { useEffect, useState } from 'react';
import { getMarketSyncStatus } from '../api/market-sync/index.js';
import config from '../config/config.js';

const SYNC_MS = config.polling.syncRefreshMs;

/**
 * A counter that goes up every few seconds while the market data sync is running, and once more
 * when it finishes, so figures that wait on market data (allocations, icons, growth) fill in as it
 * arrives instead of only at the next minute. It stays still while no sync is running, and while
 * the page is hidden.
 *
 * @returns {number}
 */
export function useSyncRefresh() {
  const [count, setCount] = useState(0);
  useEffect(() => {
    let alive = true;
    let timer = 0;
    let wasRunning = false;
    async function check() {
      let running = false;
      try {
        running = (await getMarketSyncStatus()).state === 'running';
      } catch {
        // The status is only a hint: the minute refresh still runs.
      }
      if (!alive) return;
      if (document.visibilityState !== 'hidden' && (running || wasRunning)) {
        setCount((current) => current + 1);
      }
      wasRunning = running;
      timer = window.setTimeout(check, SYNC_MS);
    }
    check();
    return () => {
      alive = false;
      window.clearTimeout(timer);
    };
  }, []);
  return count;
}
