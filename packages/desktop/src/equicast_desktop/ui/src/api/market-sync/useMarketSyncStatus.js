import { useCallback, useEffect, useState } from 'react';
import {
  getMarketSyncStatus,
  refreshMarketData,
  setMarketSyncRefreshMinutes,
  setMarketSyncThreads,
} from './market-sync.js';
import config from '../../config/config.js';

const POLL_MS = config.polling.marketSyncStatusMs;

/** @param {unknown} err */
const messageOf = (err) => (err instanceof Error ? err.message : String(err));

/**
 * Where the market data sync stands, kept current while a run is going. Returns the status (null
 * until it has loaded), any error, and ways to start a run or choose how many requests it makes
 * at once. Choosing resolves to whether it was saved.
 */
export function useMarketSyncStatus() {
  const [status, setStatus] = useState(
    /** @type {Awaited<ReturnType<typeof getMarketSyncStatus>> | null} */ (null),
  );
  const [error, setError] = useState('');
  const running = status?.state === 'running';

  // `keepError` keeps the error of a failed action on screen instead of clearing it with the reload.
  const load = useCallback((keepError = false) => {
    return getMarketSyncStatus()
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
      await refreshMarketData();
    } catch (err) {
      setError(messageOf(err));
      failed = true;
    }
    await load(failed);
  }, [load]);

  const chooseThreads = useCallback(
    /** @param {number} threads */
    async (threads) => {
      setError('');
      let saved = true;
      try {
        await setMarketSyncThreads(threads);
      } catch (err) {
        setError(messageOf(err));
        saved = false;
      }
      await load(!saved);
      return saved;
    },
    [load],
  );

  const chooseRefreshMinutes = useCallback(
    /** @param {number} minutes */
    async (minutes) => {
      setError('');
      let saved = true;
      try {
        await setMarketSyncRefreshMinutes(minutes);
      } catch (err) {
        setError(messageOf(err));
        saved = false;
      }
      await load(!saved);
      return saved;
    },
    [load],
  );

  return { status, error, refresh, reload: load, chooseThreads, chooseRefreshMinutes };
}
