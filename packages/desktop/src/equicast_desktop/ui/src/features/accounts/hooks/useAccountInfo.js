import { useCallback, useEffect, useState } from 'react';
import { getAccountInfo } from '../../../api/accounts/index.js';

/**
 * @typedef {{ id: number, name: string, description: string, account_type: string,
 *   vendor: string, icon: string | null }} AccountInfo
 */

/**
 * Loads an account's own details (name, description, type, vendor, icon) and nothing else.
 *
 * @param {number} accountId
 * @returns {{ info: AccountInfo | null, error: string, setInfo: (info: AccountInfo) => void }}
 *   `info` is null until it has loaded; `setInfo` replaces it, such as after an edit.
 */
export function useAccountInfo(accountId) {
  const [state, setState] = useState({ id: accountId, info: null, error: '' });
  useEffect(() => {
    let current = true;
    getAccountInfo(accountId)
      .then((info) => current && setState({ id: accountId, info, error: '' }))
      .catch(
        (err) =>
          current &&
          setState({
            id: accountId,
            info: null,
            error: err instanceof Error ? err.message : String(err),
          }),
      );
    return () => {
      current = false;
    };
  }, [accountId]);
  // An answer kept for another account is stale, so it counts as still loading.
  const setInfo = useCallback(
    (/** @type {AccountInfo} */ info) => setState({ id: info.id, info, error: '' }),
    [],
  );
  const fresh = state.id === accountId;
  return { info: fresh ? state.info : null, error: fresh ? state.error : '', setInfo };
}
