import './InstrumentLabel.css';
import { useState } from 'react';

const TYPE_LABELS = { Equity: 'Stock' };
const ICON_SIZE = 20;

/** A company icon served by the API, or an empty space of the same size when there is none. */
export function InstrumentIcon({ url }) {
  const [failed, setFailed] = useState(false);
  if (!url || failed) {
    return <span className="instrument-icon" aria-hidden="true" />;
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
        <InstrumentIcon url={instrument.icon_url} />
        <strong>{instrument.symbol ?? instrument.ticker}</strong>
        {instrument.name && <span className="muted">{instrument.name}</span>}
      </span>
      <TypeBadge type={instrument.instrument_type} />
    </>
  );
}
