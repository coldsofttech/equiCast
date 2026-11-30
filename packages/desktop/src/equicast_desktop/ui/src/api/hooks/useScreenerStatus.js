import { useCallback, useEffect, useState } from 'react';
import {
  getScreenerStatus,
  refreshScreener,
  setScreenerRefreshMode,
  setScreenerThreads,
} from '../api.js';

const POLL_MS = 2000;

/**
 * Where the refresh of the Screener's data stands, kept current while one is running.
 * Returns the status (null until it has loaded), any error, and ways to start a refresh or
 * choose when it runs on its own and how many requests it makes at once. The choices resolve to
 * whether they were saved.
 */
export function useScreenerStatus() {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState('');
  const running = status?.state === 'running';

  const load = useCallback(() => {
    return getScreenerStatus()
      .then((body) => {
        setStatus(body);
        setError('');
      })
      .catch((err) => setError(err.message));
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
    try {
      await refreshScreener();
    } catch (err) {
      setError(err.message);
    }
    await load();
  }, [load]);

  const chooseMode = useCallback(
    async (mode) => {
      setError('');
      let saved = true;
      try {
        await setScreenerRefreshMode(mode);
      } catch (err) {
        setError(err.message);
        saved = false;
      }
      await load();
      return saved;
    },
    [load],
  );

  const chooseThreads = useCallback(
    async (threads) => {
      setError('');
      let saved = true;
      try {
        await setScreenerThreads(threads);
      } catch (err) {
        setError(err.message);
        saved = false;
      }
      await load();
      return saved;
    },
    [load],
  );

  return { status, error, refresh, chooseMode, chooseThreads };
}
