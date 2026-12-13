import { oneDecimal, percent, ratio } from '../../../utils/format.js';

/**
 * @typedef {object} Stats
 * @property {string} [currency]
 * @property {number} [price]
 * @property {{ low: number, high: number }} [day]
 * @property {{ low: number, high: number }} [year]
 * @property {number | null} [market_cap]
 * @property {number | null} [pe_ratio]
 * @property {number | null} [beta]
 * @property {number | null} [volatility]
 * @property {number | null} [dividend_yield]
 * @property {number | null} [dividend_rate]
 * @property {string | null} [dividend_frequency]
 * @property {number | null} [payout_ratio]
 * @property {number | null} [forward_pe]
 * @property {number | null} [peg_ratio]
 * @property {number | null} [price_to_book]
 * @property {number | null} [price_to_sales]
 * @property {number | null} [ev_to_ebitda]
 * @property {number | null} [trailing_eps]
 * @property {number | null} [forward_eps]
 * @property {number | null} [free_cash_flow_per_share]
 * @property {number | null} [gross_margin]
 * @property {number | null} [operating_margin]
 * @property {number | null} [profit_margin]
 * @property {number | null} [return_on_equity]
 * @property {number | null} [return_on_assets]
 * @property {number | null} [debt_to_equity]
 * @property {number | null} [sharpe_ratio]
 * @property {number | null} [max_drawdown]
 * @property {import('../../../shared/components/RiskDetails/RiskDetails.jsx').Risk | null} [risk]
 */

/** A labelled figure and how to show it: [label, value, format]. @typedef {[string, any, (value: any) => string]} Stat */

/**
 * Formats money in the instrument's currency, falling back to two decimals for unknown codes.
 *
 * @param {string} [currency]
 * @returns {(value: number, options?: Intl.NumberFormatOptions) => string}
 */
export function moneyFormatter(currency) {
  return (value, options = {}) => {
    try {
      return new Intl.NumberFormat(undefined, {
        style: 'currency',
        currency: currency || 'USD',
        currencyDisplay: 'narrowSymbol',
        ...options,
      }).format(value);
    } catch {
      return value.toFixed(2);
    }
  };
}

/**
 * The listed figures and the grouped ones behind "See all". Values may be missing.
 *
 * @param {Stats | null} stats
 * @param {boolean} crypto A coin only has a market cap and risk figures.
 * @param {ReturnType<typeof moneyFormatter>} money
 * @returns {{ rows: Stat[], sections: [string, Stat[]][] }}
 */
export function statsSections(stats, crypto, money) {
  /** @type {Stat[]} */
  const rows = [];
  if (stats) {
    rows.push([
      'Market cap',
      stats.market_cap,
      (v) => money(v, { notation: 'compact', maximumFractionDigits: 2 }),
    ]);
    if (!crypto) rows.push(['P/E ratio', stats.pe_ratio, ratio]);
    rows.push(
      ['Beta', stats.beta, ratio],
      ['Volatility', stats.volatility, (v) => `${(v * 100).toFixed(1)}%`],
    );
    if (!crypto) {
      rows.push(
        ['Dividend yield', stats.dividend_yield, percent],
        ['Dividend rate', stats.dividend_rate, money],
        ['Dividend frequency', stats.dividend_frequency, String],
        ['Payout ratio', stats.payout_ratio, percent],
      );
    }
  }
  /** @type {[string, Stat[]][]} */
  const sections = stats
    ? [
        [
          'Valuation',
          [
            ['Trailing P/E', stats.pe_ratio, ratio],
            ['Forward P/E', stats.forward_pe, ratio],
            ['PEG ratio', stats.peg_ratio, ratio],
            ['Price/book', stats.price_to_book, ratio],
            ['Price/sales', stats.price_to_sales, ratio],
            ['EV/EBITDA', stats.ev_to_ebitda, ratio],
          ],
        ],
        [
          'Per share',
          [
            ['Trailing EPS', stats.trailing_eps, money],
            ['Forward EPS', stats.forward_eps, money],
            ['Free cash flow/share', stats.free_cash_flow_per_share, money],
          ],
        ],
        [
          'Profitability',
          [
            ['Gross margin', stats.gross_margin, oneDecimal],
            ['Operating margin', stats.operating_margin, oneDecimal],
            ['Profit margin', stats.profit_margin, oneDecimal],
            ['Return on equity', stats.return_on_equity, oneDecimal],
            ['Return on assets', stats.return_on_assets, oneDecimal],
          ],
        ],
        ['Leverage', [['Debt/equity', stats.debt_to_equity, oneDecimal]]],
        [
          'Risk',
          [
            ['Sharpe ratio', stats.sharpe_ratio, ratio],
            ['Max drawdown', stats.max_drawdown, oneDecimal],
          ],
        ],
      ]
    : [];

  return { rows, sections };
}
