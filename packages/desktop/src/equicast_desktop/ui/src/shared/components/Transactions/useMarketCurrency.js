import { useEffect, useRef, useState } from 'react';

import { getLiveQuote } from '../../../api/instruments/instruments.js';

/**
 * The currency a trade's price is typed in: the one already recorded on the trade, else the one
 * the listing quotes in (pence for `GBp`), else the one the holding is known by.
 * @param {string} symbol The picked ticker, or '' before one is picked.
 * @param {string} known The holding's currency, or ''.
 * @param {string | undefined} recorded The currency of the trade being changed.
 * @param {(currency: string) => void} onFound Called when the market gives an unknown currency.
 * @returns {string}
 */
export function useMarketCurrency(symbol, known, recorded, onFound) {
  const [looked, setLooked] = useState({ symbol: '', currency: '' });
  const latest = useRef({ known, onFound });
  useEffect(() => {
    latest.current = { known, onFound };
  });

  useEffect(() => {
    if (recorded || !symbol) return undefined;
    let current = true;
    getLiveQuote(symbol, 5)
      .then((quote) => {
        if (!current) return;
        const found = quote?.currency ?? '';
        setLooked({ symbol, currency: found });
        if (!latest.current.known) latest.current.onFound(found);
      })
      .catch(() => {
        // The holding's currency is used; without one the rate field stays hidden.
      });
    return () => {
      current = false;
    };
  }, [symbol, recorded]);

  return recorded || (looked.symbol === symbol && looked.currency) || known;
}
