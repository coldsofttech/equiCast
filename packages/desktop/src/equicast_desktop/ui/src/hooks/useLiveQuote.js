import { useEffect, useState } from 'react';
import { getLiveQuote } from '../api.js';

const POLL_MS = 15_000;

/**
 * The latest price of a symbol. The API refreshes it in the background every `minutes` minutes;
 * this only reads what it has stored, so it never waits on the market data vendor.
 */
export function useLiveQuote(symbol, minutes) {
  const [quote, setQuote] = useState(null);

  useEffect(() => {
    let current = true;
    setQuote(null);
    const load = () =>
      getLiveQuote(symbol, minutes)
        .then((next) => {
          if (current && next.price != null) setQuote(next);
        })
        .catch(() => {});
    load();
    const timer = setInterval(load, POLL_MS);
    return () => {
      current = false;
      clearInterval(timer);
    };
  }, [symbol, minutes]);

  return quote;
}
