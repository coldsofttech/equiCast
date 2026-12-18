import { useEffect, useRef, useState } from 'react';
import { getInstruments, getStats } from '../../../api/instruments/instruments.js';
import config from '../../../config/config.js';

/** @typedef {{ name: string, type: string, icon: string, currency: string }} Details */

/**
 * Look up the name, type, icon and currency of each ticker, since a file only has the tickers.
 * A few batches are looked up at a time, in ticker order, so the top of a list fills in first. A
 * ticker that cannot be found stays bare.
 *
 * @param {string[]} tickers
 * @param {{ figures?: boolean }} [options] `figures: false` leaves out the currency, which needs
 *   a second, slower request per ticker.
 * @returns {Record<string, Details>}
 */
export function useInstrumentDetails(tickers, { figures = true } = {}) {
  const [details, setDetails] = useState(/** @type {Record<string, Details>} */ ({}));
  const done = useRef(/** @type {Set<string>} */ (new Set()));
  const key = [...new Set(tickers)].sort().join(',');

  useEffect(() => {
    let current = true;
    const queue = (key ? key.split(',') : []).filter((ticker) => !done.current.has(ticker));

    /** Merge what is known so far about a ticker. */
    const learn = (ticker, found) =>
      setDetails((known) => {
        const before = new Map(Object.entries(known)).get(ticker);
        return {
          ...known,
          [ticker]: { name: '', type: '', icon: '', currency: '', ...before, ...found },
        };
      });

    /** Take batches of tickers off the queue until none are left. */
    const work = async () => {
      while (current && queue.length) {
        const batch = queue.splice(0, config.imports.detailBatchSize);
        const info = getInstruments(batch).then(
          ({ instruments }) => {
            if (!current) return;
            for (const found of instruments) {
              const ticker = batch.find(
                (item) => item.toUpperCase() === found.symbol.toUpperCase(),
              );
              learn(ticker ?? found.symbol, {
                name: found.name ?? '',
                type: found.quote_type ?? '',
                icon: found.icon_url ?? '',
              });
            }
          },
          () => {},
        );
        const stats = figures
          ? batch.map((ticker) =>
              getStats(ticker).then(
                (found) => {
                  if (current) learn(ticker, { currency: found.currency ?? '' });
                },
                () => {},
              ),
            )
          : [];
        await Promise.all([info, ...stats]);
        if (current) batch.forEach((ticker) => done.current.add(ticker));
      }
    };

    for (let i = 0; i < config.imports.detailWorkers; i += 1) work();
    return () => {
      current = false;
    };
  }, [key, figures]);

  return details;
}
