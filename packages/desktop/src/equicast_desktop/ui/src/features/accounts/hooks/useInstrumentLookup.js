import { useEffect, useRef } from 'react';
import { getInstruments } from '../../../api/instruments/index.js';
import config from '../../../config/config.js';

/**
 * @typedef {Record<string, { name: string, icon_url: string, instrument_type: string }>}
 *   Instruments
 */

/** @param {string[]} list @param {number} size */
function chunks(list, size) {
  return Array.from({ length: Math.ceil(list.length / size) }, (_, i) =>
    list.slice(i * size, (i + 1) * size),
  );
}

/**
 * Fills in the details of holdings that are not among the instruments yet.
 *
 * @param {{ symbol: string }[]} holdings
 * @param {Instruments} instruments
 * @param {(update: (existing: Instruments) => Instruments) => void} setInstruments
 */
export function useInstrumentLookup(holdings, instruments, setInstruments) {
  // Holdings the account does not hold have no details yet (including ones just allocated): look
  // them up once, many to a call, retrying the ones not answered, since the market can be slow the
  // first time it sees a symbol.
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
    /** @param {string[]} symbols @param {number} [attempts] */
    const lookup = async (symbols, attempts = 3) => {
      /** @type {string[]} */
      let unanswered = symbols;
      try {
        const { instruments: found } = await getInstruments(symbols);
        if (!mounted.current) return;
        const answered = new Set(found.map((item) => item.symbol.toUpperCase()));
        unanswered = symbols.filter((symbol) => !answered.has(symbol.toUpperCase()));
        setInstruments((existing) => {
          const next = { ...existing };
          for (const item of found) {
            const symbol = symbols.find((s) => s.toUpperCase() === item.symbol.toUpperCase());
            next[symbol ?? item.symbol] = {
              name: item.name,
              icon_url: item.icon_url ?? '',
              instrument_type: item.quote_type,
            };
          }
          return next;
        });
      } catch {
        // The whole call failed: every symbol is tried again below.
      }
      if (unanswered.length === 0) return;
      if (attempts <= 1 || !mounted.current) {
        unanswered.forEach((symbol) => requested.current.delete(symbol));
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, config.accounts.lookupRetryMs));
      if (mounted.current) await lookup(unanswered, attempts - 1);
    };
    chunks(missing, config.accounts.lookupBatchSize).forEach((symbols) => {
      lookup(symbols);
    });
  }, [holdings, instruments, setInstruments]);
}
