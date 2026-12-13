import './StatsCard.css';
import { useEffect, useState } from 'react';
import { getStats } from '../../../../api/instruments/index.js';
import { RangeBar } from '../../../../charts/price/RangeBar.jsx';
import { normalise } from '../../../../charts/price/helpers/compareTypes.js';
import { moneyFormatter, statsSections } from '../../utils/statsSections.js';
import { RiskChip } from '../RiskChip/RiskChip.jsx';

/** @typedef {import('../../utils/statsSections.js').Stats} Stats */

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

  const money = moneyFormatter(stats?.currency);
  const { rows, sections } = statsSections(stats, crypto, money);
  const shownRows = rows.filter(([, value]) => value != null);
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
        {stats?.risk && <RiskChip risk={stats.risk} />}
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
