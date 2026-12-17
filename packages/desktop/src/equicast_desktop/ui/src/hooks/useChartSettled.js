import { useCallback, useState } from 'react';

/**
 * Tells whether the account's value chart has given its first answer or failed for this load of the
 * page, so what reads the same market data, such as the risk, loads after it and not alongside it.
 * It starts again when the account or the page's `version` changes.
 *
 * @param {number | string} accountId An account's id, or an instrument's symbol.
 * @param {number} version Changes whenever the page loads its data again.
 * @returns {[boolean, () => void]} Whether the chart has settled, and what the chart calls then.
 */
export function useChartSettled(accountId, version) {
  const key = `${accountId}/${version}`;
  const [settledKey, setSettledKey] = useState('');
  const onSettled = useCallback(() => setSettledKey(key), [key]);
  return [settledKey === key, onSettled];
}
