import { useMemo, useState } from 'react';
import { useHoldingIcons } from './useHoldingIcons.js';
import { useInstrumentLookup } from './useInstrumentLookup.js';

/** @typedef {Record<string, { name: string, icon_url: string, instrument_type: string }>} Instruments */

/**
 * The name, icon and type of what the Import dialog offers, which are the account's own holdings
 * and so are not among the pie's instruments. Nothing is read while the dialog offers nothing.
 *
 * @param {number} accountId
 * @param {{ symbol: string }[]} options What the dialog offers; empty when it is closed.
 * @param {Instruments} known The pie's instruments, which are kept as they are.
 * @returns {Instruments} By symbol.
 */
export function useMoveInstruments(accountId, options, known) {
  const [looked, setLooked] = useState(/** @type {Instruments} */ ({}));
  useInstrumentLookup(options, looked, setLooked);
  const icons = useHoldingIcons(
    accountId,
    useMemo(() => options.map((item) => ({ ticker: item.symbol })), [options]),
  );
  return useMemo(() => {
    const merged = new Map(Object.entries(known));
    const lookedBySymbol = new Map(Object.entries(looked));
    for (const { symbol } of options) {
      if (merged.get(symbol)) continue;
      const found = lookedBySymbol.get(symbol);
      merged.set(symbol, {
        name: found?.name ?? '',
        instrument_type: found?.instrument_type ?? '',
        icon_url: found?.icon_url || icons[symbol.toUpperCase()] || '',
      });
    }
    return Object.fromEntries(merged);
  }, [known, options, looked, icons]);
}
