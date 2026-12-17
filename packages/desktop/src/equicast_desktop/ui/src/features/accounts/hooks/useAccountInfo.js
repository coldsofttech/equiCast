import { useCallback, useEffect, useState } from 'react';
import { getAccountInfo } from '../../../api/accounts/index.js';
import config from '../../../config/config.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';

const RETRY_MS = config.polling.pricesRetryMs;
const MAX_RETRIES = config.polling.infoMaxRetries;

/**
 * @typedef {{ id: number, name: string, description: string, account_type: string,
 *   vendor: string, icon: string | null, has_transactions?: boolean }} AccountInfo
 */

/**
 * Loads an account's own details (name, description, type, vendor, icon) and nothing else. A failed
 * call is tried again a few times, a few seconds apart, before the error is reported. The page's
 * refresh signal loads it again, quietly, keeping what is shown if that fails.
 *
 * @param {number} accountId
 * @returns {{ info: AccountInfo | null, error: string, setInfo: (info: AccountInfo) => void }}
 *   `info` is null until it has loaded; `setInfo` replaces it, such as after an edit.
 */
export function useAccountInfo(accountId) {
  const [state, setState] = useState({ id: accountId, info: null, error: '' });
  const refresh = useRefreshSignal();
  useEffect(() => {
    let current = true;
    let retry = 0;
    let failures = 0;
    const load = () =>
      getAccountInfo(accountId)
        .then((info) => current && setState({ id: accountId, info, error: '' }))
        .catch((err) => {
          if (!current) return;
          failures += 1;
          if (failures <= MAX_RETRIES) {
            retry = window.setTimeout(load, RETRY_MS);
            return;
          }
          setState((was) =>
            was.id === accountId && was.info
              ? was
              : {
                  id: accountId,
                  info: null,
                  error: err instanceof Error ? err.message : String(err),
                },
          );
        });
    load();
    return () => {
      current = false;
      window.clearTimeout(retry);
    };
  }, [accountId, refresh]);
  // An answer kept for another account is stale, so it counts as still loading.
  const setInfo = useCallback(
    (/** @type {AccountInfo} */ info) => setState({ id: info.id, info, error: '' }),
    [],
  );
  const fresh = state.id === accountId;
  return { info: fresh ? state.info : null, error: fresh ? state.error : '', setInfo };
}
