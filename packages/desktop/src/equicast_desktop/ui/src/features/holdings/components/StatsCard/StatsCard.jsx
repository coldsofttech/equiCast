import './StatsCard.css';
import { useEffect, useState } from 'react';
import { getStats } from '../../../../api/instruments/index.js';
import { RangeBar } from '../../../../charts/price/RangeBar.jsx';
import { normalise } from '../../../../charts/price/helpers/compareTypes.js';
import { oneDecimal, percent, ratio } from '../../../../utils/format.js';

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
 */

/** A labelled figure and how to show it: [label, value, format]. @typedef {[string, any, (value: any) => string]} Stat */

/**
 * Key figures for one instrument, led by its day and 52-week ranges. Loads on its own.
 * @param {{ symbol: string, type?: string }} props
 */
export function StatsCard({ symbol, type }) {
  // Keyed so a new instrument starts from a clean slate.
  return <StatsBody key={symbol} symbol={symbol} type={type} />;
}

/** @param {{ symbol: string, type?: string }} props */
function StatsBody({ symbol, type }) {
  // A coin has no earnings, dividends or balance sheet, so only its market cap and risk figures apply.
  const crypto = normalise(type) === 'cryptocurrency';
  const [stats, setStats] = useState(/** @type {Stats | null} */ (null));
  const [error, setError] = useState('');
  const [expanded, setExpanded] = useState(false);
  const [section, setSection] = useState('Valuation');

  useEffect(() => {
    let current = true;
    getStats(symbol)
      .then((body) => {
        if (current) setStats(body);
      })
      .catch((err) => {
        if (current) setError(err.message);
      });
    return () => {
      current = false;
    };
  }, [symbol]);

  /**
   * @param {number} value
   * @param {Intl.NumberFormatOptions} [options]
   */
  const money = (value, options = {}) => {
    try {
      return new Intl.NumberFormat(undefined, {
        style: 'currency',
        currency: stats?.currency || 'USD',
        currencyDisplay: 'narrowSymbol',
        ...options,
      }).format(value);
    } catch {
      return value.toFixed(2);
    }
  };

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
  const shownRows = rows.filter(([, value]) => value != null);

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
  const tabs = sections
    .filter(
      ([name, items]) => (!crypto || name === 'Risk') && items.some(([, value]) => value != null),
    )
    .map(([name]) => name);
  const current = tabs.includes(section) ? section : tabs[0];
  const tiles = (sections.find(([name]) => name === current)?.[1] ?? []).filter(
    ([, value]) => value != null,
  );

  return (
    <section className="stats-card" aria-labelledby="stats-title" aria-busy={!stats && !error}>
      <div className="stats-head">
        <h2 id="stats-title" className="cagr-title">
          Stats
        </h2>
        {tabs.length > 0 && (
          <button
            type="button"
            className="link-button stats-toggle"
            aria-expanded={expanded}
            aria-controls="stats-all"
            onClick={() => setExpanded(!expanded)}
          >
            {expanded ? 'Show less' : 'See all'}
          </button>
        )}
      </div>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {!stats && !error && (
        <div className="cagr-skeleton" role="status">
          <span className="visually-hidden">Loading stats…</span>
          <span className="cagr-skeleton-row" />
          <span className="cagr-skeleton-row" />
          <span className="cagr-skeleton-row" />
        </div>
      )}
      {stats && (
        <>
          <div className="range-grid">
            {stats.day && (
              <RangeBar label="1 day" {...stats.day} price={stats.price} format={money} />
            )}
            {stats.year && (
              <RangeBar label="52 weeks" {...stats.year} price={stats.price} format={money} />
            )}
          </div>
          <dl className="stats-list">
            {shownRows.map(([label, value, format]) => (
              <div key={label} className="stats-row">
                <dt>{label}</dt>
                <dd>{format(value)}</dd>
              </div>
            ))}
          </dl>
          <div id="stats-all" className="stats-more" data-open={expanded}>
            <div className="stats-more-inner">
              <div className="stats-tabs" role="group" aria-label="Metric group">
                {tabs.map((name) => (
                  <button
                    key={name}
                    type="button"
                    aria-pressed={current === name}
                    tabIndex={expanded ? 0 : -1}
                    onClick={() => setSection(name)}
                  >
                    {name}
                  </button>
                ))}
              </div>
              <div className="stats-tiles" key={current}>
                {tiles.map(([label, value, format], index) => (
                  <div
                    key={label}
                    className="stats-tile"
                    style={{ animationDelay: `${index * 50}ms` }}
                  >
                    <span className="stats-tile-label">{label}</span>
                    <strong>{format(value)}</strong>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
