import './InstrumentLabel.css';
import { useState } from 'react';
import config from '../../../config/config.json';

// Types arrive as codes (MUTUALFUND) or names (Mutual Fund), so both are matched without spaces.
const TYPE_LABELS = new Map([
  ['equity', 'Stock'],
  ['mutualfund', 'Fund'],
  ['index', 'Index'],
  ['currency', 'Currency'],
  ['future', 'Futures'],
  ['cryptocurrency', 'Cryptocurrency'],
]);
// Spellings that share one colour.
const TYPE_STYLES = new Map([
  ['mutualfund', 'fund'],
  ['futures', 'future'],
]);
const ICON_SIZE = config.glyphs.size;

const CHART = ['M3 3v18h18', 'M7 15l4-4 3 3 5-6'];
const GLYPHS = new Map(
  Object.entries({
    chart: CHART,
    metal: ['M5 18l2-9h10l2 9z', 'M9 13h6'],
    energy: ['M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z'],
    grain: [
      'M12 21V8',
      'M12 8c-3 0-4-2-4-4 3 0 4 2 4 4z',
      'M12 8c3 0 4-2 4-4-3 0-4 2-4 4z',
      'M12 14c-3 0-4-2-4-4',
      'M12 14c3 0 4-2 4-4',
    ],
    currency: ['M4 8h14', 'M14 4l4 4-4 4', 'M20 16H6', 'M10 12l-4 4 4 4'],
    crypto: ['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z', 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z'],
  }),
);

// Futures root symbols by commodity group; anything else gets the chart glyph.
const FUTURE_GROUPS = Object.entries(config.glyphs.futureGroups);

/**
 * The glyph kind for an instrument that has no provider icon.
 * @param {string} [symbol]
 * @param {string} [type]
 * @returns {string}
 */
function glyphKind(symbol, type) {
  if ((type ?? '').toLowerCase() === 'currency') return 'currency';
  if ((type ?? '').toLowerCase() === 'cryptocurrency') return 'crypto';
  if ((type ?? '').toLowerCase() !== 'future') return 'chart';
  const letters = (symbol ?? '').toUpperCase().match(/^[A-Z]+/)?.[0] ?? '';
  // A contract symbol is a root, a month code and a year (GCZ26), so try the longest root first.
  for (const root of [letters, letters.slice(0, 3), letters.slice(0, 2)]) {
    const group = FUTURE_GROUPS.find(([, roots]) => roots.includes(root));
    if (group) return group[0];
  }
  return 'chart';
}

/**
 * A generic glyph, shown for an instrument that has no provider icon.
 * @param {{ symbol?: string, type?: string, className?: string }} props
 */
export function InstrumentGlyph({ symbol, type, className = 'instrument-icon' }) {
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
      {(GLYPHS.get(glyphKind(symbol, type)) ?? CHART).map((d) => (
        <path key={d} d={d} />
      ))}
    </svg>
  );
}

/**
 * A company icon served by the API; otherwise a generic glyph.
 * @param {{ url?: string, symbol?: string, type?: string }} props
 */
export function InstrumentIcon({ url, symbol, type }) {
  const [failed, setFailed] = useState(false);
  if (!url || failed) return <InstrumentGlyph symbol={symbol} type={type} />;
  return (
    <img
      className="instrument-icon"
      src={url}
      alt=""
      loading="lazy"
      width={ICON_SIZE}
      height={ICON_SIZE}
      onError={() => setFailed(true)}
    />
  );
}

/**
 * An instrument's type, such as Stock or ETF, as a coloured badge.
 * @param {{ type?: string }} props
 */
export function TypeBadge({ type }) {
  if (!type) return null;
  const key = type.toLowerCase().replace(/[^a-z]/g, '');
  return (
    <span className={`type-badge type-badge-${TYPE_STYLES.get(key) ?? key}`}>
      {TYPE_LABELS.get(key) ?? type}
    </span>
  );
}

/**
 * An instrument's icon, ticker and name, with its type as a badge on the right.
 * @param {{ instrument: { symbol?: string, ticker?: string, name?: string, icon_url?: string, instrument_type?: string } }} props
 */
export function InstrumentLabel({ instrument }) {
  return (
    <>
      <span className="instrument-name">
        <InstrumentIcon
          url={instrument.icon_url}
          symbol={instrument.symbol ?? instrument.ticker}
          type={instrument.instrument_type}
        />
        <strong>{instrument.symbol ?? instrument.ticker}</strong>
        {instrument.name && <span className="muted">{instrument.name}</span>}
      </span>
      <TypeBadge type={instrument.instrument_type} />
    </>
  );
}
