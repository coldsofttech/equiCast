import { useCallback, useEffect, useState } from 'react';
import { listAccountsPage } from '../../../api/accounts/index.js';
import { defaultSorting, nextSorting } from '../utils/accountColumns.js';
import { defaultPageSize } from '../../../utils/pageSize.js';

/**
 * @typedef {{ id: number, name: string, description: string, icon: string, account_type: string,
 *   vendor: string, value: number, profit: number, profit_pct: number, holdings_count: number,
 *   pies_count: number, unpriced_count: number }} Account
 */

/**
 * One page at a time of the user's accounts.
 *
 * @param {number} refreshKey Fetches the page again whenever it changes.
 */
export function useAccountsPage(refreshKey) {
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(defaultPageSize);
  const [version, setVersion] = useState(0);
  const [sorting, setSorting] = useState(defaultSorting);
  const [found, setFound] = useState(
    /** @type {{ key: string, total: number, items: Account[], error: string } | null} */ (null),
  );
  const key = `${page}|${size}|${version}|${refreshKey}|${sorting.sort}|${sorting.order}`;

  useEffect(() => {
    let active = true;
    listAccountsPage(page, size, sorting.sort, sorting.order)
      .then((result) => {
        if (!active) return;
        // The last account of a page can go away, leaving it empty: step back to the one before.
        if (result.items.length === 0 && page > 1) setPage(page - 1);
        else setFound({ key, total: result.total, items: result.items, error: '' });
      })
      .catch((err) => {
        if (active) setFound({ key, total: 0, items: [], error: err.message });
      });
    return () => {
      active = false;
    };
  }, [page, size, sorting, key]);

  /** @param {number} next */
  const changeSize = useCallback((next) => {
    setSize(next);
    setPage(1);
  }, []);
  /** @param {string} column Sorts by it, or flips the order when it is already the one. */
  const sortBy = useCallback((column) => {
    setSorting((was) => nextSorting(was, column));
    setPage(1);
  }, []);
  const reload = useCallback(() => setVersion((was) => was + 1), []);
  const ready = found?.key === key;
  return {
    items: found?.items ?? [],
    total: found?.total ?? 0,
    error: ready ? found.error : '',
    loading: !ready,
    page,
    setPage,
    size,
    changeSize,
    sorting,
    sortBy,
    reload,
    version,
  };
}
