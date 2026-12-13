import { percentText } from '../../../../utils/percent.js';
import { ProBadge } from '../../../../shared/components/ProBadge/ProBadge.jsx';

/**
 * The holdings adding most to the volatility.
 *
 * @param {{ rows: { symbol: string, name: string, level: number | null, percent: number,
 *   contribution: number }[] }} props
 */
export function RiskContributors({ rows }) {
  if (rows.length === 0) return null;
  return (
    <div className="risk-list">
      <h3>
        What drives this risk <ProBadge />
      </h3>
      <ul>
        {rows.map(({ symbol, name, level, percent, contribution }) => (
          <li key={symbol}>
            <span>{name || symbol}</span>
            <span className="risk-list__detail">
              {percentText(contribution)} of the risk, {percentText(percent)} of the value,{' '}
              {level == null ? 'not rated' : `level ${level}`}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
