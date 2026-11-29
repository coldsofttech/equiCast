import './StatsCard.css';
import { useEffect, useState } from 'react';
import { getStats } from '../../api/api.js';
import { RangeBar } from '../../charts/range/RangeBar.jsx';
import { normalise } from '../../charts/price/compareTypes.js';

const percent = (value) => `${(value * 100).toFixed(2)}%`;
const ratio = (value) => value.toFixed(2);
const oneDecimal = (value) => `${(value * 100).toFixed(1)}%`;

/** Key figures for one instrument, led by its day and 52-week ranges. Loads on its own. */
export function StatsCard({ symbol, type }) {
  // A coin has no earnings, dividends or balance sheet, so only its market cap and risk figures apply.
  const crypto = normalise(type) === 'cryptocurrency';
  const [stats, setStats] = useState(null);
  const [error, setError] = useState('');
  const [expanded, setExpanded] = useState(false);
  const [section, setSection] = useState('Valuation');

  useEffect(() => {
    let current = true;
    setStats(null);
    setError('');
    setExpanded(false);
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

  const rows = stats
    ? [
        ['Market cap', stats.market_cap, (v) => money(v, { notation: 'compact', maximumFractionDigits: 2 })],
        ...(crypto ? [] : [['P/E ratio', stats.pe_ratio, ratio]]),
        ['Beta', stats.beta, ratio],
        ['Volatility', stats.volatility, (v) => `${(v * 100).toFixed(1)}%`],
        ...(crypto
          ? []
          : [
              ['Dividend yield', stats.dividend_yield, percent],
              ['Dividend rate', stats.dividend_rate, money],
              ['Dividend frequency', stats.dividend_frequency, String],
              ['Payout ratio', stats.payout_ratio, percent],
            ]),
      ].filter(([, value]) => value != null)
    : [];

  const sections = stats
    ? {
        Valuation: [
          ['Trailing P/E', stats.pe_ratio, ratio],
          ['Forward P/E', stats.forward_pe, ratio],
          ['PEG ratio', stats.peg_ratio, ratio],
          ['Price/book', stats.price_to_book, ratio],
          ['Price/sales', stats.price_to_sales, ratio],
          ['EV/EBITDA', stats.ev_to_ebitda, ratio],
        ],
        'Per share': [
          ['Trailing EPS', stats.trailing_eps, money],
          ['Forward EPS', stats.forward_eps, money],
          ['Free cash flow/share', stats.free_cash_flow_per_share, money],
        ],
        Profitability: [
          ['Gross margin', stats.gross_margin, oneDecimal],
          ['Operating margin', stats.operating_margin, oneDecimal],
          ['Profit margin', stats.profit_margin, oneDecimal],
          ['Return on equity', stats.return_on_equity, oneDecimal],
          ['Return on assets', stats.return_on_assets, oneDecimal],
        ],
        Leverage: [['Debt/equity', stats.debt_to_equity, oneDecimal]],
        Risk: [
          ['Sharpe ratio', stats.sharpe_ratio, ratio],
          ['Max drawdown', stats.max_drawdown, oneDecimal],
        ],
      }
    : {};
  const tabs = Object.keys(sections).filter(
    (name) => (!crypto || name === 'Risk') && sections[name].some(([, value]) => value != null),
  );
  const current = tabs.includes(section) ? section : tabs[0];
  const tiles = current ? sections[current].filter(([, value]) => value != null) : [];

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
            {rows.map(([label, value, format]) => (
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
                  <div key={label} className="stats-tile" style={{ animationDelay: `${index * 50}ms` }}>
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
