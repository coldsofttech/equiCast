import './RangeBar.css';
import { useEffect, useState } from 'react';

/**
 * Where the current price sits between a period's low and high: a red-to-green track with a
 * marker that slides to the price. `format` turns a price into text.
 *
 * @param {object} props
 * @param {string} props.label
 * @param {number} props.low
 * @param {number} props.high
 * @param {number | null | undefined} props.price
 * @param {(value: number) => string} props.format
 */
export function RangeBar({ label, low, high, price, format }) {
  // The marker counts as revealed only once a frame has painted for the current values, so a change
  // snaps it back to the start and slides it again without setting state synchronously in the effect.
  const key = `${low}|${high}|${price}`;
  const [revealedKey, setRevealedKey] = useState(/** @type {string | null} */ (null));
  const revealed = revealedKey === key;

  useEffect(() => {
    const frame = requestAnimationFrame(() => setRevealedKey(key));
    return () => cancelAnimationFrame(frame);
  }, [key]);

  const span = high - low;
  const position = span > 0 && price != null ? Math.min(Math.max((price - low) / span, 0), 1) : 0.5;
  const offHigh = high > 0 && price != null ? (high - price) / high : null;
  const aboveLow = low > 0 && price != null ? (price - low) / low : null;

  return (
    <div
      className="range-bar"
      role="img"
      aria-label={`${label}: low ${format(low)}, high ${format(high)}${
        price != null ? `, now ${format(price)}` : ''
      }`}
    >
      <p className="range-heading">{label}</p>
      <div className="range-track">
        <span className="range-marker" style={{ left: `${revealed ? position * 100 : 0}%` }} />
      </div>
      <p className="range-ends">
        <span>
          <span className="range-end-label">Low</span>
          <strong>{format(low)}</strong>
        </span>
        <span>
          <span className="range-end-label">High</span>
          <strong>{format(high)}</strong>
        </span>
      </p>
      {offHigh != null && aboveLow != null && (
        <p className="muted range-hint">
          {(offHigh * 100).toFixed(1)}% below high · {(aboveLow * 100).toFixed(1)}% above low
        </p>
      )}
    </div>
  );
}
