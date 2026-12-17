import { useEffect, useState } from 'react';
import config from '../../../config/config.js';
import { useRefreshSignal } from '../../../hooks/refreshSignal.js';

/** @typedef {import('../../price/helpers/priceSeries.js').Bar} Bar */

const RETRY_MS = config.polling.pricesRetryMs;
const MAX_RETRY_MS = config.polling.seriesMaxRetryMs;
const MAX_RETRIES = config.polling.seriesMaxRetries;

/**
 * Loads a series of bars, again every `minutes` minutes when asked, so a live chart stays current.
 * While an answer says some symbols are not priced yet (`unpriced_count` above zero) it asks again,
 * waiting longer each time up to a limit, because the prices are fetched in the background and
 * `pricing` stays true meanwhile. `waiting` stays true after it gives up while prices are missing. `fetcher` may be null to load nothing, and must keep its identity between
 * renders to avoid a reload.
 * @param {(() => Promise<any>) | null} fetcher
 * @param {(body: any) => Bar[]} convert Turns the response into bars.
 * @param {number} [minutes] Minutes between reloads; 0 loads once.
 * @returns {{ bars: Bar[] | null, error: string, pricing: boolean, waiting: boolean }}
 */
export function useSeries(fetcher, convert, minutes = 0) {
  const [state, setState] = useState(
    /** @type {{ fetcher: unknown, bars: Bar[] | null, error: string, pricing: boolean,
      waiting: boolean }} */ ({
      fetcher: null,
      bars: null,
      error: '',
      pricing: false,
      waiting: false,
    }),
  );

  // A page that provides a refresh signal loads the series again, quietly, whenever it goes up.
  const refresh = useRefreshSignal();

  useEffect(() => {
    if (!fetcher) return undefined;
    let current = true;
    let retry = 0;
    let tries = 0;
    const load = () => {
      window.clearTimeout(retry);
      return fetcher()
        .then((body) => {
          if (!current) return;
          const waiting = body?.unpriced_count > 0;
          tries = waiting ? tries + 1 : 0;
          const pricing = waiting && tries < MAX_RETRIES;
          setState({ fetcher, bars: convert(body), error: '', pricing, waiting });
          if (pricing) {
            retry = window.setTimeout(load, Math.min(RETRY_MS * 2 ** (tries - 1), MAX_RETRY_MS));
          }
        })
        .catch((err) => {
          if (current) {
            setState((previous) => ({
              fetcher,
              bars: previous.fetcher === fetcher ? previous.bars : null,
              error: err instanceof Error ? err.message : String(err),
              pricing: false,
              waiting: false,
            }));
          }
        });
    };
    load();
    const timer = minutes > 0 ? setInterval(load, minutes * 60_000) : null;
    return () => {
      current = false;
      window.clearTimeout(retry);
      if (timer) clearInterval(timer);
    };
  }, [fetcher, convert, minutes, refresh]);

  // What was loaded for another fetcher is not shown while the new one loads.
  return fetcher && state.fetcher === fetcher
    ? { bars: state.bars, error: state.error, pricing: state.pricing, waiting: state.waiting }
    : { bars: null, error: '', pricing: false, waiting: false };
}
