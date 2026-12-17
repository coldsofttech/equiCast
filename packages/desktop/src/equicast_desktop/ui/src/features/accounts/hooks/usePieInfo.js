import { useCallback, useEffect, useState } from 'react';
import { getPieInfo } from '../../../api/accounts/index.js';
import config from '../../../config/config.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';

const RETRY_MS = config.polling.pricesRetryMs;
const MAX_RETRIES = config.polling.infoMaxRetries;

/**
 * @typedef {{ id: number, name: string, description: string, icon: string | null,
 *   account_name: string, has_transactions?: boolean }} PieInfo
 */

/**
 * Loads a pie's own details (name, description, icon, its account's name) and nothing else. A
 * failed call is tried again a few times, a few seconds apart, before the error is reported. The
 * page's refresh signal loads it again, quietly, keeping what is shown if that fails.
 *
 * @param {number} accountId
 * @param {number} pieId
 * @returns {{ info: PieInfo | null, error: string, setInfo: (info: PieInfo) => void }}
 *   `info` is null until it has loaded; `setInfo` replaces it, such as after an edit.
 */
export function usePieInfo(accountId, pieId) {
  const key = `${accountId}/${pieId}`;
  const [state, setState] = useState({ key, info: null, error: '' });
  const refresh = useRefreshSignal();
  useEffect(() => {
    let current = true;
    let retry = 0;
    let failures = 0;
    const load = () =>
      getPieInfo(accountId, pieId)
        .then((info) => current && setState({ key, info, error: '' }))
        .catch((err) => {
          if (!current) return;
          failures += 1;
          if (failures <= MAX_RETRIES) {
            retry = window.setTimeout(load, RETRY_MS);
            return;
          }
          setState((was) =>
            was.key === key && was.info
              ? was
              : { key, info: null, error: err instanceof Error ? err.message : String(err) },
          );
        });
    load();
    return () => {
      current = false;
      window.clearTimeout(retry);
    };
  }, [accountId, pieId, key, refresh]);
  const setInfo = useCallback(
    (/** @type {PieInfo} */ info) =>
      setState((was) => ({ key: was.key, info: { ...was.info, ...info }, error: '' })),
    [],
  );
  // An answer kept for another pie is stale, so it counts as still loading.
  const fresh = state.key === key;
  return { info: fresh ? state.info : null, error: fresh ? state.error : '', setInfo };
}
