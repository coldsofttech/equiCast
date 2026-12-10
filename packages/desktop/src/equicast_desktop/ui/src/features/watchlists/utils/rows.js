// Joins a list's symbols with their figures, then filters and sorts the rows.

/**
 * @typedef {{ symbol: string, position: number, note: string }} Item
 * @typedef {{ symbol: string, name?: string, currency?: string, price?: number | null,
 *   base_currency?: string, base_price?: number | null, change_day_pct?: number | null,
 *   change_1w_pct?: number | null, change_1m_pct?: number | null, change_1y_pct?: number | null,
 *   market_cap?: number | null, pe_ratio?: number | null, dividend_yield?: number | null,
 *   week52_low?: number | null, week52_high?: number | null, trend?: number[],
 *   instrument_type?: string, icon_url?: string | null, since_added_pct?: number | null,
 *   history_pending?: boolean, ex_dividend_date?: string }} Quote
 * @typedef {Item & Quote} Row
 */

/** @param {Item[]} items @param {Quote[]} quotes @returns {Row[]} */
export function mergeRows(items, quotes) {
  const bySymbol = new Map(quotes.map((quote) => [quote.symbol, quote]));
  return items.map((item) => ({ ...bySymbol.get(item.symbol), ...item }));
}

/**
 * The rows whose symbol or name holds `text`, in the order of `sort`. Rows with no value for the
 * sorted column go last either way.
 * @param {Row[]} rows
 * @param {string} text
 * @param {{ key: string, ascending: boolean }} sort
 */
export function arrangeRows(rows, text, sort) {
  const wanted = text.trim().toLowerCase();
  const found = wanted
    ? rows.filter((row) => `${row.symbol} ${row.name ?? ''}`.toLowerCase().includes(wanted))
    : [...rows];
  const direction = sort.ascending ? 1 : -1;
  return found.sort((a, b) => {
    const left = Reflect.get(a, sort.key);
    const right = Reflect.get(b, sort.key);
    if (left == null || right == null) return Number(left == null) - Number(right == null);
    if (typeof left === 'string') return direction * left.localeCompare(String(right));
    return direction * (Number(left) - Number(right));
  });
}
