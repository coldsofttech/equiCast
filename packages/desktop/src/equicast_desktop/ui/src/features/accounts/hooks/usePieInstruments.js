import { useEffect, useMemo, useState } from 'react';
import { listHoldingQuantities } from '../../../api/accounts/index.js';
import { useHoldingIcons } from './useHoldingIcons.js';
import { useInstrumentLookup } from './useInstrumentLookup.js';

/** @typedef {Record<string, { name: string, icon_url: string, instrument_type: string }>} Instruments */

/**
 * The name and icon of each symbol in the pie, looked up in the background, with the stored icon
 * link filling in where the lookup has none. Also the tickers the account itself holds, from stored
 * data, which a trade in the pie needs to know whether it adds a new holding.
 *
 * @param {number} accountId
 * @param {number} pieId
 * @param {{ symbol: string }[]} holdings
 * @param {number} version Goes up when the pie's holdings change.
 * @returns {{ instruments: Instruments, held: string[] }}
 */
export function usePieInstruments(accountId, pieId, holdings, version) {
  const [looked, setLooked] = useState(/** @type {Instruments} */ ({}));
  const [held, setHeld] = useState(/** @type {string[]} */ ([]));
  useInstrumentLookup(holdings, looked, setLooked);
  const icons = useHoldingIcons(
    accountId,
    useMemo(() => holdings.map((item) => ({ ticker: item.symbol })), [holdings]),
    pieId,
  );
  useEffect(() => {
    let alive = true;
    listHoldingQuantities(accountId)
      .then((items) => alive && setHeld(items.map((item) => item.ticker)))
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, [accountId, version]);
  const instruments = useMemo(
    () =>
      Object.fromEntries(
        Object.entries(looked).map(([symbol, found]) => [
          symbol,
          { ...found, icon_url: found.icon_url || icons[symbol.toUpperCase()] || '' },
        ]),
      ),
    [looked, icons],
  );
  return { instruments, held };
}
