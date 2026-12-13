// Joins a watchlist's symbols with their figures.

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
