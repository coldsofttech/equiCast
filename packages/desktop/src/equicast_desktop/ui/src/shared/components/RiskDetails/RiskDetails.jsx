import './RiskDetails.css';
import legal from '../../../content/legal.json';
import { ratio } from '../../../utils/format.js';
import { riskReason, typeRange, windowText } from '../../../utils/riskText.js';

/**
 * @typedef {object} Risk
 * @property {number | null} level 1 to 7, or null when not rated.
 * @property {string} name
 * @property {string | null} [description]
 * @property {number | null} [volatility] Yearly, in percent.
 * @property {number | null} [drawdown] Worst fall, in percent.
 * @property {number | null} [beta]
 * @property {{ start: string, end: string } | null} [window]
 * @property {string} reason
 * @property {boolean} [limited_data]
 * @property {string | null} [type_label]
 * @property {number | null} [lowest_level]
 * @property {number | null} [highest_level]
 */

/**
 * Why an instrument has its risk level, and the figures it comes from.
 *
 * @param {{ id: string, risk: Risk, children?: import('react').ReactNode }} props
 */
export function RiskDetails({ id, risk, children }) {
  const figures = [
    ['Volatility', risk.volatility, (v) => `${v.toFixed(1)}% a year`],
    ['5-year maximum drawdown', risk.drawdown, (v) => `${v.toFixed(1)}%`],
    ['Beta', risk.beta, ratio],
    ['Window used', risk.window, windowText],
  ].filter(([, value]) => value != null);
  const range = typeRange(risk);

  return (
    <div
      id={id}
      className={children ? 'risk-panel risk-panel--wide' : 'risk-panel'}
      role="group"
      aria-label="Risk details"
    >
      <p className="risk-title">
        {risk.level == null ? risk.name : `${risk.name} risk (level ${risk.level})`}
      </p>
      {risk.description && <p>{risk.description}</p>}
      {risk.limited_data && <p className="risk-limited">Limited data</p>}
      {figures.length > 0 && (
        <dl>
          {figures.map(([label, value, format]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{format(value)}</dd>
            </div>
          ))}
        </dl>
      )}
      <p className="risk-why">{risk.level == null ? 'Why not rated' : 'Why this level'}</p>
      <p>{riskReason(risk.reason)}</p>
      {range && <p>{range}</p>}
      {children}
      <p className="risk-disclaimer">{legal.disclaimers.risk}</p>
    </div>
  );
}
