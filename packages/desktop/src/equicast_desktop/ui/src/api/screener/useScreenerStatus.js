import { useCallback, useEffect, useState } from 'react';
import {
  getScreenerStatus,
  refreshScreener,
  resetScreener,
  setScreenerRefreshMode,
  setScreenerThreads,
} from './screener.js';
import config from '../../config/config.json';

const POLL_MS = config.polling.screenerStatusMs;

/** @param {unknown} err */
const messageOf = (err) => (err instanceof Error ? err.message : String(err));

/**
 * Where the refresh of the Screener's data stands, kept current while one is running.
 * Returns the status (null until it has loaded), any error, and ways to start a refresh or
 * choose when it runs on its own and how many requests it makes at once. The choices resolve to
 * whether they were saved.
 */
export function useScreenerStatus() {
  const [status, setStatus] = useState(
    /** @type {Awaited<ReturnType<typeof getScreenerStatus>> | null} */ (null),
  );
  const [error, setError] = useState('');
  const running = status?.state === 'running';

  // `keepError` keeps the error of a failed action on screen instead of clearing it with the reload.
  const load = useCallback((keepError = false) => {
    return getScreenerStatus()
      .then((body) => {
        setStatus(body);
        if (keepError !== true) setError('');
      })
      .catch((err) => setError(messageOf(err)));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!running) return undefined;
    const timer = setInterval(load, POLL_MS);
    return () => clearInterval(timer);
  }, [running, load]);

  const refresh = useCallback(async () => {
    setError('');
    let failed = false;
    try {
      await refreshScreener();
    } catch (err) {
      setError(messageOf(err));
      failed = true;
    }
    await load(failed);
  }, [load]);

  const reset = useCallback(async () => {
    setError('');
    let failed = false;
    try {
      await resetScreener();
    } catch (err) {
      setError(messageOf(err));
      failed = true;
    }
    await load(failed);
  }, [load]);

  const chooseMode = useCallback(
    /** @param {'daily'|'weekly'|'manual'} mode */
    async (mode) => {
      setError('');
      let saved = true;
      try {
        await setScreenerRefreshMode(mode);
      } catch (err) {
        setError(messageOf(err));
        saved = false;
      }
      await load(!saved);
      return saved;
    },
    [load],
  );

  const chooseThreads = useCallback(
    /** @param {number} threads */
    async (threads) => {
      setError('');
      let saved = true;
      try {
        await setScreenerThreads(threads);
      } catch (err) {
        setError(messageOf(err));
        saved = false;
      }
      await load(!saved);
      return saved;
    },
    [load],
  );

  return { status, error, refresh, reset, reload: load, chooseMode, chooseThreads };
}
