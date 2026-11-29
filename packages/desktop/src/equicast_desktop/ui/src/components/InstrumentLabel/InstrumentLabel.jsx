import './InstrumentLabel.css';
import { useState } from 'react';

const TYPE_LABELS = { Equity: 'Stock' };
const ICON_SIZE = 20;

/** A generic chart glyph, shown for an index that has no provider icon. */
export function IndexGlyph({ className = 'instrument-icon' }) {
  return (
    <svg
      className={`${className} index-glyph`}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M3 3v18h18" />
      <path d="M7 15l4-4 3 3 5-6" />
    </svg>
  );
}

/** Whether an instrument type, as Yahoo names it, is an index. */
export function isIndex(type) {
  return (type ?? '').toLowerCase() === 'index';
}

/**
 * A company icon served by the API; a chart glyph for an index without one; otherwise an empty
 * space of the same size.
 */
export function InstrumentIcon({ url, type }) {
  const [failed, setFailed] = useState(false);
  if (!url || failed) {
    return isIndex(type) ? (
      <IndexGlyph />
    ) : (
      <span className="instrument-icon" aria-hidden="true" />
    );
  }
  return (
    <img
      className="instrument-icon"
      src={url}
      alt=""
      width={ICON_SIZE}
      height={ICON_SIZE}
      onError={() => setFailed(true)}
    />
  );
}

/** An instrument's type, such as Stock or ETF, as a coloured badge. */
export function TypeBadge({ type }) {
  if (!type) return null;
  return (
    <span className={`type-badge type-badge-${type.toLowerCase()}`}>
      {TYPE_LABELS[type] ?? type}
    </span>
  );
}

/** An instrument's icon, ticker and name, with its type as a badge on the right. */
export function InstrumentLabel({ instrument }) {
  return (
    <>
      <span className="instrument-name">
        <InstrumentIcon url={instrument.icon_url} type={instrument.instrument_type} />
        <strong>{instrument.symbol ?? instrument.ticker}</strong>
        {instrument.name && <span className="muted">{instrument.name}</span>}
      </span>
      <TypeBadge type={instrument.instrument_type} />
    </>
  );
}
