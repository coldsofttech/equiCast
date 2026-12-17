import { useMemo } from 'react';
import { useInstrumentDetails } from './useInstrumentDetails.js';

/** @typedef {import('./useInstrumentDetails.js').Details} Details */

/**
 * The details of each ticker under review: the name and type the preview already has, shown at
 * once, filled out with what is looked up afterwards. Only `tickers` are looked up, so pass the
 * ones on show; a ticker looked up once stays known.
 *
 * @param {string[]} tickers The tickers to look up.
 * @param {{ symbol?: string | null, name?: string, instrument_type?: string }[]} instruments
 * @returns {Record<string, Details>}
 */
export function useReviewDetails(tickers, instruments) {
  const looked = useInstrumentDetails(tickers, { figures: false });
  return useMemo(() => {
    const details = new Map(Object.entries(looked));
    for (const [symbol, { name, type }] of Object.entries(previewDetails(instruments))) {
      const known = details.get(symbol);
      details.set(symbol, {
        icon: '',
        currency: '',
        ...known,
        name: known?.name || name,
        type: known?.type || type,
      });
    }
    return Object.fromEntries(details);
  }, [looked, instruments]);
}

/**
 * The name and type of each ticker that the preview already has, with no lookup.
 *
 * @param {{ symbol?: string | null, name?: string, instrument_type?: string }[]} instruments
 * @returns {Record<string, { name: string, type: string }>}
 */
export function previewDetails(instruments) {
  return Object.fromEntries(
    instruments
      .filter(({ symbol, name }) => symbol && name)
      .map(({ symbol, name, instrument_type: label }) => [
        symbol,
        // The search says "Mutual Fund" where the rest of the app says "MUTUALFUND".
        { name, type: (label ?? '').replace(/\s/g, '').toUpperCase() },
      ]),
  );
}
