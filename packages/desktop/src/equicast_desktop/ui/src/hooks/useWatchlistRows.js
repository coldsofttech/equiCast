import { useCallback, useEffect, useState } from 'react';
import {
  getBuiltInQuotes,
  getWatchlistItems,
  getWatchlistQuotes,
} from '../api/watchlists/index.js';
import config from '../config/config.json';
import { mergeRows } from '../utils/watchlistRows.js';

const { pendingRetryMs, pendingRetries } = config.watchlists;

/**
 * The rows of one watchlist. While some charts are still downloading the figures are read again,
 * a limited number of times.
 * @param {number | string | undefined} id A list's id, or the key of a built-in list.
 */
export function useWatchlistRows(id) {
  const [state, setState] = useState({
    id: /** @type {number | string | undefined} */ (undefined),
    rows: /** @type {import('../utils/watchlistRows.js').Row[]} */ ([]),
    error: '',
  });
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((current) => current + 1), []);

  useEffect(() => {
    if (id === undefined) return undefined;
    let current = true;
    let timer = 0;
    let retries = 0;
    const load = async () => {
      /** @type {Parameters<typeof mergeRows>[0]} */
      let items = [];
      try {
        // A built-in list is made as it is read, so its symbols and figures arrive together.
        const builtIn = typeof id === 'string';
        const figures = builtIn ? await getBuiltInQuotes(id) : [];
        items = builtIn
          ? figures.map((quote, position) => ({ symbol: quote.symbol, position, note: '' }))
          : await getWatchlistItems(id);
        if (!current) return;
        // A user's list keeps loading until its figures arrive too.
        const quotes = builtIn || !items.length ? figures : await getWatchlistQuotes(id);
        if (!current) return;
        setState({ id, rows: mergeRows(items, quotes), error: '' });
        if (quotes.some((quote) => quote.history_pending) && retries < pendingRetries) {
          retries += 1;
          timer = window.setTimeout(load, pendingRetryMs);
        }
      } catch (err) {
        if (!current) return;
        const message = err instanceof Error ? err.message : String(err);
        setState((previous) => ({
          id,
          // Without figures the symbols still show, so they can be removed.
          rows: previous.id === id ? previous.rows : mergeRows(items, []),
          error: message,
        }));
      }
    };
    load();
    return () => {
      current = false;
      window.clearTimeout(timer);
    };
  }, [id, version]);

  const loading = state.id !== id;
  return { rows: loading ? [] : state.rows, error: loading ? '' : state.error, loading, reload };
}
