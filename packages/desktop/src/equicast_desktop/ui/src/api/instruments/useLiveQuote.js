import { useEffect, useState } from 'react';
import { getLiveQuote } from './instruments.js';
import config from '../../config/config.json';

const POLL_MS = config.polling.liveQuoteMs;

/**
 * The latest price of a symbol. The API refreshes it in the background every `minutes` minutes;
 * this only reads what it has stored, so it never waits on the market data vendor.
 *
 * @param {string} symbol
 * @param {number} minutes
 */
export function useLiveQuote(symbol, minutes) {
  const key = `${symbol}|${minutes}`;
  // The quote is kept with the key it was fetched for, so a new symbol or interval reads as empty
  // until its own price arrives, without resetting state inside the effect.
  const [loaded, setLoaded] = useState(
    /** @type {{ key: string, quote: Awaited<ReturnType<typeof getLiveQuote>> } | null} */ (null),
  );

  useEffect(() => {
    let current = true;
    const load = () =>
      getLiveQuote(symbol, minutes)
        .then((next) => {
          if (current && next.price != null) setLoaded({ key, quote: next });
        })
        .catch(() => {});
    load();
    const timer = setInterval(load, POLL_MS);
    return () => {
      current = false;
      clearInterval(timer);
    };
  }, [symbol, minutes, key]);

  return loaded?.key === key ? loaded.quote : null;
}
