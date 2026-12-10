import './PressureCard.css';
import { useEffect, useState } from 'react';
import { getPressure } from '../../api/instruments/index.js';
import config from '../../config/config.json';
import { useReducedMotion } from '../../hooks/useReducedMotion.js';

const COUNT_MS = config.charts.countMs;

/**
 * Counts from zero up to `value` once `active`, easing out; jumps there if motion is reduced.
 *
 * @param {number} value
 * @param {boolean} active
 */
function useCountUp(value, active) {
  const [shown, setShown] = useState(0);
  const reduced = useReducedMotion();

  useEffect(() => {
    if (!active || reduced) return undefined;
    /** @type {number} */
    let frame = 0;
    /** @type {number | undefined} */
    let start;
    /** @param {number} now */
    const step = (now) => {
      start ??= now;
      const progress = Math.min((now - start) / COUNT_MS, 1);
      setShown(value * (1 - (1 - progress) ** 3));
      if (progress < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => {
      cancelAnimationFrame(frame);
      setShown(0);
    };
  }, [value, active, reduced]);

  if (!active) return 0;
  return reduced ? value : shown;
}

/** @param {{ value: number, active: boolean, className: string }} props */
function Share({ value, active, className }) {
  const shown = useCountUp(value, active);
  return <span className={className}>{Math.round(shown * 100)}%</span>;
}

/**
 * Buyers against sellers over the last year as a split bar. It is a technical proxy for
 * order-flow sentiment, not real order counts. Loads on its own, like the CAGR card.
 *
 * @param {{ symbol: string, isIndex?: boolean }} props
 */
export function PressureCard({ symbol, isIndex = false }) {
  const [result, setResult] = useState(
    /** @type {{ symbol: string | null, split: { buyers: number, sellers: number } | null, error: string }} */ ({
      symbol: null,
      split: null,
      error: '',
    }),
  );
  const [revealedFor, setRevealedFor] = useState(/** @type {string | null} */ (null));

  // Results are keyed by symbol, so a symbol change shows the loading state without resetting in the effect.
  const settled = result.symbol === symbol;
  const split = settled ? result.split : null;
  const error = settled ? result.error : '';
  const loaded = settled && !error;
  const revealed = revealedFor === symbol;

  useEffect(() => {
    let current = true;
    getPressure(symbol)
      .then((body) => {
        if (!current) return;
        setResult({ symbol, split: body.buyers == null ? null : body, error: '' });
        requestAnimationFrame(() => {
          if (current) setRevealedFor(symbol);
        });
      })
      .catch((err) => {
        if (current) setResult({ symbol, split: null, error: err.message });
      });
    return () => {
      current = false;
    };
  }, [symbol]);

  const buyers = split ? split.buyers : 0;
  const sellers = split ? split.sellers : 0;

  // An index without usable volume has nothing to show, so the card is left out altogether.
  if (isIndex && loaded && !split) return null;

  return (
    <section
      className="pressure-card"
      aria-labelledby="pressure-title"
      aria-busy={!loaded && !error}
    >
      <h2 id="pressure-title" className="cagr-title">
        Buy/Sell rating
      </h2>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {!loaded && !error && (
        <div className="cagr-skeleton" role="status">
          <span className="visually-hidden">Loading rating…</span>
          <span className="cagr-skeleton-row" />
        </div>
      )}
      {loaded && !split && <p className="muted">Not enough trading history yet.</p>}
      {split && (
        <>
          <div className="pressure-figures">
            <span>
              <Share value={sellers} active={revealed} className="pressure-sellers" />
              <span className="pressure-side">Sellers</span>
            </span>
            <span>
              <span className="pressure-side">Buyers</span>
              <Share value={buyers} active={revealed} className="pressure-buyers" />
            </span>
          </div>
          <div
            className="pressure-bar"
            role="img"
            aria-label={`${Math.round(sellers * 100)}% sellers, ${Math.round(buyers * 100)}% buyers`}
          >
            <span
              className="pressure-fill pressure-fill-sellers"
              style={{ width: revealed ? `${sellers * 100}%` : '0%' }}
            />
            <span
              className="pressure-fill pressure-fill-buyers"
              style={{ width: revealed ? `${buyers * 100}%` : '0%' }}
            />
          </div>
        </>
      )}
      <p className="muted cagr-note">
        {isIndex
          ? 'Buy/sell volume pressure over the trailing year, derived from price action and the combined volume of the index’s constituents — a technical proxy for order-flow sentiment, not literal buy/sell order counts.'
          : 'Buy/sell volume pressure over the trailing year, derived from price and volume action — a technical proxy for order-flow sentiment, not literal buy/sell order counts.'}
      </p>
    </section>
  );
}
