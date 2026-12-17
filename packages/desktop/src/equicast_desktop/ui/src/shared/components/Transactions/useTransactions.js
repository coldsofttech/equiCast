import { useCallback, useEffect, useState } from 'react';
import { listScopeTransactions, listTransactions } from '../../../api/accounts/index.js';
import { defaultPageSize } from '../../../utils/pageSize.js';

/**
 * @typedef {{ id: number, trade_date: string, side: string, quantity: number, price: number,
 *   currency: string, fx_rate: number | null, cost_price: number, total_value: number,
 *   pie_id: number, pie_name: string, opening: boolean, balance: number, realised: number | null, edited_at: string | null,
 *   original: { trade_date: string, side: string, quantity: number, price: number,
 *     fx_rate: number | null } | null }} Transaction
 */

/**
 * One page at a time of a holding's trades in an account, or of every holding in the account (or
 * in `pieId`) when there is no `symbol`, filtered by side and sorted.
 * @param {number | undefined} accountId
 * @param {string} [symbol]
 * @param {number} [pieId]
 * @param {string | null} [refreshKey] Fetches the page again whenever it changes.
 */
export function useTransactions(accountId, symbol, pieId, refreshKey) {
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(defaultPageSize);
  const [side, setSide] = useState('');
  const [sort, setSort] = useState({ key: 'date', ascending: false });
  const [version, setVersion] = useState(0);
  const [found, setFound] = useState(
    /** @type {{ key: string, total: number, items: Transaction[], error: string } | null} */ (
      null
    ),
  );
  const key = `${accountId}|${symbol}|${pieId}|${page}|${size}|${side}|${sort.key}|${sort.ascending}|${version}|${refreshKey ?? ''}`;

  useEffect(() => {
    if (accountId === undefined) return undefined;
    let active = true;
    const query = { page, size, side, sort: sort.key, ascending: sort.ascending };
    (symbol
      ? listTransactions(accountId, symbol, query)
      : listScopeTransactions(accountId, pieId ?? null, query)
    )
      .then((result) => {
        if (!active) return;
        // Deleting the last row of a page leaves it empty: step back to the one before.
        if (result.items.length === 0 && page > 1) setPage(page - 1);
        else setFound({ key, total: result.total, items: result.items, error: '' });
      })
      .catch((err) => active && setFound({ key, total: 0, items: [], error: err.message }));
    return () => {
      active = false;
    };
  }, [accountId, symbol, pieId, page, size, side, sort, key]);

  /** @param {string} next */
  const filterSide = useCallback((next) => {
    setSide(next);
    setPage(1);
  }, []);
  /** @param {string} key Sorts by it; asking again flips the direction. */
  const sortBy = useCallback((key) => {
    setSort((was) => ({ key, ascending: was.key === key && !was.ascending }));
    setPage(1);
  }, []);
  /** @param {number} next */
  const changeSize = useCallback((next) => {
    setSize(next);
    setPage(1);
  }, []);
  const reload = useCallback(() => setVersion((was) => was + 1), []);
  const ready = found?.key === key;
  return {
    items: ready ? found.items : (found?.items ?? []),
    total: found?.total ?? 0,
    error: ready ? found.error : '',
    loading: !ready,
    page,
    setPage,
    size,
    changeSize,
    side,
    filterSide,
    sort,
    sortBy,
    reload,
  };
}
