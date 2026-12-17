import { useEffect, useRef } from 'react';
import { getInstrument } from '../../../api/instruments/index.js';
import config from '../../../config/config.js';

/**
 * @typedef {Record<string, { name: string, icon_url: string, instrument_type: string }>}
 *   Instruments
 */

/**
 * Fills in the details of holdings that are not among the instruments yet.
 *
 * @param {{ symbol: string }[]} holdings
 * @param {Instruments} instruments
 * @param {(update: (existing: Instruments) => Instruments) => void} setInstruments
 */
export function useInstrumentLookup(holdings, instruments, setInstruments) {
  // Holdings the account does not hold have no details yet (including ones just allocated): look
  // each one up once, retrying, since the market can be slow the first time it sees a symbol.
  const requested = useRef(/** @type {Set<string>} */ (new Set()));
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  useEffect(() => {
    const missing = holdings
      .map((item) => item.symbol)
      .filter((symbol) => !Object.hasOwn(instruments, symbol) && !requested.current.has(symbol));
    missing.forEach((symbol) => requested.current.add(symbol));
    /** @param {string} symbol @param {number} [attempts] */
    const lookup = async (symbol, attempts = 3) => {
      try {
        return await getInstrument(symbol);
      } catch (err) {
        if (attempts <= 1 || !mounted.current) throw err;
        await new Promise((resolve) => setTimeout(resolve, config.accounts.lookupRetryMs));
        return lookup(symbol, attempts - 1);
      }
    };
    missing.forEach((symbol) => {
      lookup(symbol)
        .then((item) => {
          if (!mounted.current) return;
          setInstruments((existing) => ({
            ...existing,
            [symbol]: {
              name: item.name,
              icon_url: item.icon_url,
              instrument_type: item.quote_type,
            },
          }));
        })
        .catch(() => requested.current.delete(symbol));
    });
  }, [holdings, instruments, setInstruments]);
}
