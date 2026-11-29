import './CagrCard.css';
import { useEffect, useState } from 'react';
import { getCagr } from '../../api/api.js';

const PERIODS = [10, 5, 3, 2, 1];

const COUNT_MS = 900;

function percent(value) {
  return `${value >= 0 ? '+' : ''}${(value * 100).toFixed(2)}%`;
}

/** Counts from zero up to `value` once `active`, easing out; jumps straight there if motion is reduced. */
function useCountUp(value, active, delay = 0) {
  const [shown, setShown] = useState(0);

  useEffect(() => {
    if (!active) {
      setShown(0);
      return undefined;
    }
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      setShown(value);
      return undefined;
    }
    let frame;
    let start;
    const step = (now) => {
      start ??= now;
      const progress = Math.min(Math.max((now - start - delay) / COUNT_MS, 0), 1);
      setShown(value * (1 - (1 - progress) ** 3));
      if (progress < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [value, active, delay]);

  return shown;
}

function Figure({ value, active, delay, className }) {
  const shown = useCountUp(value, active, delay);
  return <span className={className}>{percent(shown)}</span>;
}

/**
 * Compound annual growth over the trailing 10, 5, 3, 2 and 1 years, as bars growing out of a
 * centre line (green up, red down) scaled to the largest figure. Loads on its own, so the page
 * header never waits for price history; windows without enough history are left out.
 */
export function CagrCard({ symbol, priceOnly = false, income = 'dividends', rateChange = false }) {
  const [rates, setRates] = useState(null);
  const [error, setError] = useState('');
  const [revealed, setRevealed] = useState(false);

  useEffect(() => {
    let current = true;
    setRates(null);
    setError('');
    setRevealed(false);
    getCagr(symbol)
      .then((body) => {
        if (!current) return;
        setRates(body.cagr);
        requestAnimationFrame(() => {
          if (current) setRevealed(true);
        });
      })
      .catch((err) => {
        if (current) setError(err.message);
      });
    return () => {
      current = false;
    };
  }, [symbol]);

  const rows = rates
    ? PERIODS.filter((years) => rates[years] != null).map((years) => ({
        years,
        value: rates[years],
      }))
    : [];
  const hero = rows[0];
  const largest = Math.max(...rows.map((row) => Math.abs(row.value)), Number.EPSILON);

  return (
    <section className="cagr-card" aria-labelledby="cagr-title" aria-busy={!rates && !error}>
      <div className="cagr-head">
        <div>
          <h2 id="cagr-title" className="cagr-title">
            {rateChange ? 'Rate change' : 'CAGR'}
          </h2>
          {hero && (
            <Figure
              value={hero.value}
              active={revealed}
              delay={0}
              className={`cagr-hero ${hero.value >= 0 ? 'cagr-up-text' : 'cagr-down-text'}`}
            />
          )}
        </div>
        {hero && <span className="cagr-hero-note">per year, last {hero.years} years</span>}
      </div>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {!rates && !error && (
        <div className="cagr-skeleton" role="status">
          <span className="visually-hidden">Loading growth…</span>
          {PERIODS.map((years) => (
            <span key={years} className="cagr-skeleton-row" />
          ))}
        </div>
      )}
      {rates && rows.length === 0 && <p className="muted">Not enough price history yet.</p>}
      {rows.length > 0 && (
        <ul className="cagr-list">
          {rows.map(({ years, value }, index) => {
            const share = revealed ? (Math.abs(value) / largest) * 50 : 0;
            return (
              <li
                key={years}
                className="cagr-row"
                style={{ animationDelay: `${index * 80}ms` }}
                title={`Annualised over the last ${years} ${years === 1 ? 'year' : 'years'}`}
              >
                <span className="cagr-label">-{years}Y</span>
                <span className="cagr-track" aria-hidden="true">
                  <span
                    className={`cagr-bar ${value >= 0 ? 'cagr-up' : 'cagr-down'}`}
                    style={{ width: `${share}%`, transitionDelay: `${index * 80}ms` }}
                  />
                </span>
                <Figure
                  value={value}
                  active={revealed}
                  delay={index * 80}
                  className={`cagr-value ${value >= 0 ? 'cagr-up-text' : 'cagr-down-text'}`}
                />
              </li>
            );
          })}
        </ul>
      )}
      <p className="muted cagr-note">
        {rateChange
          ? 'Annualised change in the exchange rate over each trailing window.'
          : priceOnly
          ?'Compound annual growth rate over each trailing window, price return excluding dividends.'
          : `Compound annual growth rate over each trailing window, including reinvested ${income}.`}
      </p>
    </section>
  );
}
