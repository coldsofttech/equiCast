import './ConcentrationSummary.css';
import { percentText } from '../../../../utils/percent.js';
import { useLicenseType } from '../../../../hooks/useLicenseType.js';
import { ProBadge } from '../../../../shared/components/ProBadge/ProBadge.jsx';

/** @typedef {import('../../../../api/accounts/pieAllocation.js').Concentration} Concentration */

const TONES = { 'Well spread': 'good', Moderate: 'mid', Concentrated: 'high' };

/**
 * How concentrated sectors or industries are. The label is guidance, not advice. The largest group,
 * effective number and top-3 share appear only when the Pro add-on supplies them, marked as Pro unless the whole card around them already is.
 * @param {object} props
 * @param {string} props.title
 * @param {Concentration} [props.data]
 * @param {boolean} [props.badges] Whether to mark the Pro measures.
 */
export function ConcentrationSummary({ title, data, badges = true }) {
  const trial = useLicenseType() === 'trial';
  if (!data || data.groups === 0) return null;
  const measures = [
    data.largest != null && ['Largest', `${data.largest_name} ${percentText(data.largest)}`, true],
    ['Groups', data.groups],
    data.effective_number != null && ['Effective number', data.effective_number.toFixed(1), true],
    data.top3_share != null && ['Top 3', percentText(data.top3_share), true],
  ].filter(Boolean);
  return (
    <div className="concentration-summary" role="group" aria-label={`${title} concentration`}>
      <span className="concentration-summary__title">{title}</span>
      {data.label && (
        <span
          className={`concentration-summary__label concentration-summary__label--${
            TONES[data.label] ?? 'mid'
          }`}
        >
          {data.label}
        </span>
      )}
      <ul className="concentration-summary__chips">
        {measures.map(([label, value, addon]) => {
          const pro = addon && badges && trial;
          return (
            <li
              key={label}
              className={`concentration-summary__chip${pro ? ' concentration-summary__chip--pro' : ''}`}
            >
              {pro && <ProBadge compact />}
              {pro && ' '}
              <span className="concentration-summary__name">{label}</span>{' '}
              <span className="concentration-summary__value">{value}</span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
