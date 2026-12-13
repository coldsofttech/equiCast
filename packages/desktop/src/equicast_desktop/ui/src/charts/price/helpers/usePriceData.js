import { useEffect, useState } from 'react';
import { getEvents, getHistory, getIntraday } from '../../../api/instruments/index.js';
import { toBars, toIntradayBars } from './priceSeries.js';

/** @typedef {import('./priceSeries.js').Bar} Bar */

/** @type {{ bars: Bar[] | null, error: string }} */
const NO_HISTORY = { bars: null, error: '' };

/**
 * Loads one instrument's daily history; `symbol` may be empty to load nothing.
 * @param {string} symbol
 * @param {(symbol: string) => Promise<any>} [load] Where it comes from; must keep its identity.
 */
export function useHistory(symbol, load = getHistory) {
  const [state, setState] = useState(
    /** @type {{ symbol: string, bars: Bar[] | null, error: string }} */ ({
      symbol: '',
      ...NO_HISTORY,
    }),
  );

  useEffect(() => {
    if (!symbol) return undefined;
    let current = true;
    load(symbol)
      .then((body) => {
        if (current) setState({ symbol, bars: toBars(body), error: '' });
      })
      .catch((err) => {
        if (current) setState({ symbol, bars: null, error: err.message });
      });
    return () => {
      current = false;
    };
  }, [symbol, load]);

  // What was loaded for another symbol is not shown, so a switch starts from nothing.
  return symbol && state.symbol === symbol ? { bars: state.bars, error: state.error } : NO_HISTORY;
}

/**
 * Loads an instrument's key events, so the chart knows whether there is anything to offer.
 * @param {string} symbol
 * @param {boolean} enabled
 */
export function useEvents(symbol, enabled) {
  const [state, setState] = useState(
    /** @type {{ symbol: string, events: any[] | null, error: string }} */ ({
      symbol: '',
      events: null,
      error: '',
    }),
  );

  useEffect(() => {
    if (!enabled || !symbol || state.symbol === symbol) return undefined;
    let current = true;
    getEvents(symbol)
      .then((body) => {
        if (current) setState({ symbol, events: body.events, error: '' });
      })
      .catch((err) => {
        if (current) setState({ symbol, events: [], error: err.message });
      });
    return () => {
      current = false;
    };
  }, [enabled, symbol, state.symbol]);

  return enabled && symbol && state.symbol === symbol ? state : { events: null, error: '' };
}

/**
 * Loads the `interval` bars (5m or 1h), and the latest session's hours, while one is set, and again every `minutes` minutes
 * so the chart stays live without the user doing anything.
 * @param {string} symbol
 * @param {string | null} interval
 * @param {number} minutes
 */
export function useIntraday(symbol, interval, minutes) {
  const key = `${symbol}|${interval}`;
  const [state, setState] = useState(
    /** @type {{ key: string, series: { bars: Bar[], session: { start: number, end: number } | null } | null }} */ ({
      key: '',
      series: null,
    }),
  );

  useEffect(() => {
    if (!symbol || !interval) return undefined;
    let current = true;
    const load = () =>
      getIntraday(symbol, interval)
        .then((body) => {
          if (current) {
            setState({
              key: `${symbol}|${interval}`,
              series: {
                bars: toIntradayBars(body),
                session: body.session_start
                  ? { start: Date.parse(body.session_start), end: Date.parse(body.session_end) }
                  : null,
              },
            });
          }
        })
        .catch(() => {});
    load();
    const timer = setInterval(load, minutes * 60_000);
    return () => {
      current = false;
      clearInterval(timer);
    };
  }, [symbol, interval, minutes]);

  // Bars loaded for another symbol or interval are not shown while the new ones load.
  return symbol && interval && state.key === key ? state.series : null;
}
