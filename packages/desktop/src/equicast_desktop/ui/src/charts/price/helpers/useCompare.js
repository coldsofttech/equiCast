import { useState } from 'react';
import { getBenchmarkHistory } from '../../../api/benchmark/index.js';
import { useBenchmark } from '../../../hooks/useBenchmark.js';
import { needsBenchmark } from './compareTypes.js';
import { useHistory } from './usePriceData.js';

/**
 * The instrument compared against `symbol` and its history. A new instrument starts without one,
 * and an index that needs Pro is dropped when the license no longer covers it.
 * @param {string} symbol
 * @param {string} instrumentType
 */
export function useCompare(symbol, instrumentType) {
  const [picked, setCompare] = useState(
    /** @type {{ symbol: string, instrument_type?: string } | null} */ (null),
  );
  const [prevSymbol, setPrevSymbol] = useState(symbol);
  if (prevSymbol !== symbol) {
    setPrevSymbol(symbol);
    setCompare(null);
  }
  const available = useBenchmark();
  const benchmark = needsBenchmark(instrumentType, picked?.instrument_type);
  const compare = benchmark && !available ? null : picked;
  const { bars: compareBars, error: compareError } = useHistory(
    compare?.symbol ?? '',
    benchmark ? getBenchmarkHistory : undefined,
  );
  return { compare, setCompare, compareBars, compareError };
}
