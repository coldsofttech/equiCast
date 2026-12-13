import { percentText } from '../../../../utils/percent.js';
import { unratedReason } from '../../../../utils/riskText.js';

/**
 * The holdings left out of the level, with their share of the value and why.
 *
 * @param {{ rows: { symbol: string, name: string, percent: number | null, reason: string }[] }}
 *   props
 */
export function RiskUnrated({ rows }) {
  if (rows.length === 0) return null;
  return (
    <div className="risk-list">
      <h3>Not rated holdings</h3>
      <ul>
        {rows.map(({ symbol, name, percent, reason }) => (
          <li key={symbol}>
            <span>{name || symbol}</span>
            <span className="risk-list__detail">
              {percent == null ? '' : `${percentText(percent)} of the value. `}
              {unratedReason(reason)}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
