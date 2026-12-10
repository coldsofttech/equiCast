import { useState } from 'react';
import { InstrumentGlyph } from '../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';

/**
 * The instrument's icon, or a glyph for its type where there is none or it cannot be loaded.
 * @param {object} props
 * @param {{ symbol: string, icon_url?: string | null, quote_type?: string }} props.instrument
 * @param {string} props.className
 * @param {number} [props.size]
 */
export function HoldingLogo({ instrument, className, size }) {
  // The address that failed, so that another instrument's icon is still tried.
  const [failed, setFailed] = useState('');
  const url = instrument.icon_url;
  if (url && url !== failed) {
    return (
      <img
        className={className}
        src={url}
        alt=""
        width={size}
        height={size}
        onError={() => setFailed(url)}
      />
    );
  }
  return (
    <InstrumentGlyph
      symbol={instrument.symbol}
      type={instrument.quote_type}
      className={className}
    />
  );
}
