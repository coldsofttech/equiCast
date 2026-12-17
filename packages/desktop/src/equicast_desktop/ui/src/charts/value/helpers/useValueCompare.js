import { useMemo, useState } from 'react';
import { getBenchmarkHistory } from '../../../api/benchmark/index.js';
import { useBenchmark } from '../../../hooks/useBenchmark.js';
import { toBars } from '../../price/helpers/priceSeries.js';
import { indexSymbol } from './indexItems.js';
import { useSeries } from './useSeries.js';

/**
 * What a value chart is compared with, another of its kind or a market index, and its history.
 * @param {((id: string) => Promise<any>) | undefined} loadCompare Loads another of its kind.
 */
export function useValueCompare(loadCompare) {
  const [picked, setCompare] = useState(/** @type {{ id: string, label: string } | null} */ (null));
  const available = useBenchmark();
  const compare = picked && indexSymbol(picked.id) && !available ? null : picked;
  const id = compare?.id;

  const fetcher = useMemo(() => {
    if (!id || !loadCompare) return null;
    const symbol = indexSymbol(id);
    return symbol ? () => getBenchmarkHistory(symbol) : () => loadCompare(id);
  }, [id, loadCompare]);
  const series = useSeries(fetcher, toBars);

  return { compare, setCompare, compareSeries: series };
}
