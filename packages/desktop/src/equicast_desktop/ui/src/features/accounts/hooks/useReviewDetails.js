import { useMemo } from 'react';
import { useInstrumentDetails } from './useInstrumentDetails.js';

/** @typedef {import('./useInstrumentDetails.js').Details} Details */

/**
 * The details of each ticker under review: the name and type the preview already has, shown at
 * once, filled out with what is looked up afterwards.
 *
 * @param {string[]} tickers
 * @param {{ symbol?: string | null, name?: string, instrument_type?: string }[]} instruments
 * @returns {Record<string, Details>}
 */
export function useReviewDetails(tickers, instruments) {
  const looked = useInstrumentDetails(tickers, { figures: false });
  return useMemo(() => {
    const details = new Map(Object.entries(looked));
    for (const { symbol, name, instrument_type: label } of instruments) {
      if (!symbol || !name) continue;
      const known = details.get(symbol);
      details.set(symbol, {
        icon: '',
        currency: '',
        ...known,
        name: known?.name || name,
        // The search says "Mutual Fund" where the rest of the app says "MUTUALFUND".
        type: known?.type || (label ?? '').replace(/\s/g, '').toUpperCase(),
      });
    }
    return Object.fromEntries(details);
  }, [looked, instruments]);
}
