import { useCallback, useMemo, useState } from 'react';
import { usePager } from '../../../hooks/usePager.js';
import { sortRows } from '../utils/sortRows.js';
import { previewDetails, useReviewDetails } from './useReviewDetails.js';
import { defaultPageSize } from '../../../utils/pageSize.js';

/**
 * @typedef {{ ticker: string, quantity: number, average_price: number, existing: boolean }} Position
 * @typedef {{ row_number: number, ticker: string | null, reason: string }} InvalidRow
 */

/**
 * The rows of an import review that are on show: the positions that match the filters, sorted and
 * split into pages, and the rows left out. Icons are looked up only for what is on show.
 *
 * @param {{ positions: Position[], invalid: InvalidRow[],
 *   instruments: { symbol?: string | null, name?: string, instrument_type?: string }[],
 *   filters: { query: string, status: string, selection: string }, chosen: Set<string>,
 *   sort: { key: string, ascending: boolean }, errorSort: { key: string, ascending: boolean },
 *   readyOpen: boolean, busy: boolean }} props
 */
export function useReviewRows({
  positions,
  invalid,
  instruments,
  filters: { query, status, selection },
  chosen,
  sort,
  errorSort,
  readyOpen,
  busy,
}) {
  // Names and types come with the preview, so filtering and sorting need no lookup.
  const known = useMemo(() => previewDetails(instruments), [instruments]);

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const rows = positions.filter(
      (item) =>
        (!needle ||
          item.ticker.toLowerCase().includes(needle) ||
          (known[item.ticker]?.name ?? '').toLowerCase().includes(needle)) &&
        (status === 'all' || (status === 'held') === item.existing) &&
        (selection === 'all' || (selection === 'selected') === chosen.has(item.ticker)),
    );
    const keys = {
      ticker: (/** @type {Position} */ item) => item.ticker,
      shares: (/** @type {Position} */ item) => item.quantity,
      price: (/** @type {Position} */ item) => item.average_price,
      type: (/** @type {Position} */ item) => known[item.ticker]?.type ?? '',
      status: (/** @type {Position} */ item) => Number(item.existing),
    };
    return sortRows(rows, keys[/** @type {keyof typeof keys} */ (sort.key)], sort.ascending);
  }, [positions, known, query, status, selection, chosen, sort]);

  const pager = usePager(
    visible,
    defaultPageSize(),
    `${query}|${status}|${selection}|${sort.key}|${sort.ascending}`,
  );
  // Icons are looked up only for the rows on show, so a big file does not queue hundreds of
  // vendor requests ahead of the save. A miss leaves a ticker bare.
  const [onShow, setOnShow] = useState(/** @type {Record<string, string[]>} */ ({}));
  const showTrades = useCallback(
    (tickers) => setOnShow((now) => ({ ...now, trades: tickers })),
    [],
  );
  const showDuplicates = useCallback(
    (tickers) => setOnShow((now) => ({ ...now, duplicates: tickers })),
    [],
  );
  // Saving looks the same vendor up, so no new lookup starts while it runs; it would only queue
  // ahead of the save.
  const details = useReviewDetails(
    busy
      ? []
      : [
          ...new Set([
            ...(readyOpen ? pager.shown.map((item) => item.ticker) : []),
            ...Object.values(onShow).flat(),
          ]),
        ],
    instruments,
  );

  const visibleInvalid = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const rows = invalid.filter(
      (row) => !needle || (row.ticker ?? '').toLowerCase().includes(needle),
    );
    const keys = {
      row: (/** @type {InvalidRow} */ row) => row.row_number,
      ticker: (/** @type {InvalidRow} */ row) => row.ticker ?? '',
      reason: (/** @type {InvalidRow} */ row) => row.reason,
    };
    return sortRows(
      rows,
      keys[/** @type {keyof typeof keys} */ (errorSort.key)],
      errorSort.ascending,
    );
  }, [invalid, query, errorSort]);

  return { visible, visibleInvalid, pager, details, showTrades, showDuplicates };
}
