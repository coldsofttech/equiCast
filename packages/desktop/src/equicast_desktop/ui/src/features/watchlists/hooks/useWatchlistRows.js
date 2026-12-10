import { useCallback, useEffect, useState } from 'react';
import { getWatchlistItems, getWatchlistQuotes } from '../../../api/watchlists/index.js';
import config from '../../../config/config.json';
import { mergeRows } from '../utils/rows.js';

const { pendingRetryMs, pendingRetries } = config.watchlists;

/**
 * The rows of one watchlist. While some charts are still downloading the figures are read again,
 * a limited number of times.
 * @param {number | undefined} id
 */
export function useWatchlistRows(id) {
  const [state, setState] = useState({
    id: /** @type {number | undefined} */ (undefined),
    rows: /** @type {import('../utils/rows.js').Row[]} */ ([]),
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
      try {
        const items = await getWatchlistItems(id);
        if (!current) return;
        // The symbols show at once; their figures follow.
        setState((previous) => ({
          id,
          rows: previous.id === id ? previous.rows : mergeRows(items, []),
          error: '',
        }));
        const quotes = items.length ? await getWatchlistQuotes(id) : [];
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
          rows: previous.id === id ? previous.rows : [],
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
