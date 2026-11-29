import { useCallback, useEffect, useState } from 'react';
import { getScreenerStatus, refreshScreener, setScreenerRefreshMode } from '../api.js';

const POLL_MS = 2000;

/**
 * Where the refresh of the Screener's data stands, kept current while one is running.
 * Returns the status (null until it has loaded), any error, and ways to start a refresh or
 * choose when it runs on its own.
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
      try {
        await setScreenerRefreshMode(mode);
      } catch (err) {
        setError(err.message);
      }
      await load();
    },
    [load],
  );

  return { status, error, refresh, chooseMode };
}
