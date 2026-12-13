import './RiskComposition.css';
import { percentText } from '../../../../utils/percent.js';
import { ProBadge } from '../../../../shared/components/ProBadge/ProBadge.jsx';

/**
 * The value at each risk level as one stacked bar with its legend.
 *
 * @param {{ rows: { level: number | null, name: string, percent: number }[] }} props
 */
export function RiskComposition({ rows }) {
  const shown = rows.filter(({ percent }) => percent > 0);
  const starts = shown.map((_, index) =>
    shown.slice(0, index).reduce((sum, { percent }) => sum + percent, 0),
  );
  return (
    <div className="risk-composition">
      <h3>
        Value by risk level <ProBadge />
      </h3>
      <svg viewBox="0 0 100 8" preserveAspectRatio="none" aria-hidden="true">
        {shown.map(({ level, percent }, index) => (
          <rect
            key={level ?? 'none'}
            data-level={level ?? 'none'}
            x={starts.at(index)}
            width={percent}
            height="8"
          />
        ))}
      </svg>
      <ul aria-label="Value by risk level">
        {shown.map(({ level, name, percent }) => (
          <li key={level ?? 'none'}>
            <span className="risk-swatch" data-level={level ?? 'none'} aria-hidden="true" />
            <span>{name}</span>
            <strong>{percentText(percent)}</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}
