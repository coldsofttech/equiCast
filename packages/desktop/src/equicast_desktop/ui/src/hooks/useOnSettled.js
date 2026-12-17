import { useEffect } from 'react';

/**
 * Calls `onSettled` once a series has given its first answer or failed, so something that reads
 * the same market data can load after it. It does not wait for missing prices, which may never
 * arrive for delisted holdings.
 *
 * @param {{ bars: unknown[] | null, error: string }} series What `useSeries` gave.
 * @param {() => void} [onSettled] Must keep its identity between renders.
 */
export function useOnSettled({ bars, error }, onSettled) {
  const settled = Boolean(error) || bars !== null;
  useEffect(() => {
    if (settled) onSettled?.();
  }, [settled, onSettled]);
}
