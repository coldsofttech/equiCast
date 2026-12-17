import { createContext, useContext, useEffect, useState } from 'react';
import { pendingRequests } from '../api/core/api.js';
import config from '../config/config.js';

const REFRESH_MS = config.polling.accountRefreshMs;
const IDLE_MS = config.polling.accountRefreshIdleMs;

/**
 * The page's refresh signal: a number that goes up each time everything on the page should load
 * again. It is 0 outside a page that provides one, so nothing else refreshes.
 */
export const RefreshSignal = createContext(0);

/**
 * The page's refresh signal; add it to an effect's dependencies to load again whenever it goes up.
 * @returns {number}
 */
export function useRefreshSignal() {
  return useContext(RefreshSignal);
}

/**
 * A counter that goes up every minute, so a page can load all its figures again and mend a glitch
 * by itself. A round waits while a call is still on its way, and none starts while the page is
 * hidden; one starts as soon as it is shown again.
 *
 * @returns {number}
 */
export function useMinuteRefresh() {
  const [count, setCount] = useState(0);
  useEffect(() => {
    let timer = 0;
    let missed = false;
    /** @param {number} ms */
    const schedule = (ms) => {
      window.clearTimeout(timer);
      timer = window.setTimeout(fire, ms);
    };
    function fire() {
      if (document.visibilityState === 'hidden') {
        missed = true;
        schedule(REFRESH_MS);
      } else if (pendingRequests() > 0) {
        schedule(IDLE_MS);
      } else {
        missed = false;
        setCount((current) => current + 1);
        schedule(REFRESH_MS);
      }
    }
    const onVisible = () => {
      if (missed && document.visibilityState === 'visible') fire();
    };
    document.addEventListener('visibilitychange', onVisible);
    schedule(REFRESH_MS);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener('visibilitychange', onVisible);
    };
  }, []);
  return count;
}
