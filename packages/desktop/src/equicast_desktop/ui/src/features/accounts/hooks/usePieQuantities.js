import { useEffect, useState } from 'react';
import { listPieHoldingQuantities } from '../../../api/accounts/index.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';

/**
 * The pie's symbols and quantities from stored data, which answer before the priced holdings do,
 * so the page knows at once whether there is anything to chart. A failed call keeps what is shown.
 *
 * @param {number} accountId
 * @param {number} pieId
 * @param {number} version Goes up when the pie's holdings change.
 * @returns {{ ticker: string, quantity: number }[] | null} Null until the first answer.
 */
export function usePieQuantities(accountId, pieId, version) {
  const key = `${accountId}/${pieId}`;
  const [state, setState] = useState({ key, items: null });
  const refresh = useRefreshSignal();
  useEffect(() => {
    let alive = true;
    listPieHoldingQuantities(accountId, pieId)
      .then((items) => alive && setState({ key, items }))
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, [accountId, pieId, key, version, refresh]);
  return state.key === key ? state.items : null;
}
