import './ConcentrationSummary.css';

/** @typedef {import('../../../../api/accounts/pieAllocation.js').Concentration} Concentration */

const TONES = { 'Well spread': 'good', Moderate: 'mid', Concentrated: 'high' };

/** @param {number} value */
const percentText = (value) => `${value.toFixed(value >= 10 ? 0 : 1)}%`;

/**
 * @param {object} props
 * @param {string} props.title
 * @param {Concentration} props.data
 */
function Row({ title, data }) {
  if (!data || data.groups === 0) return null;
  return (
    <li className="concentration-summary__row">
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
      <span>
        Largest: {data.largest_name} {percentText(data.largest)}
      </span>
      <span>{data.groups} groups</span>
      {data.effective_number != null && (
        <span>Effective number: {data.effective_number.toFixed(1)}</span>
      )}
      {data.top3_share != null && <span>Top 3: {percentText(data.top3_share)}</span>}
    </li>
  );
}

/**
 * How concentrated the sectors and industries are. The label is guidance, not advice. The effective
 * number and the top-3 share appear only when the Pro add-on supplies them.
 * @param {object} props
 * @param {import('../../../../api/accounts/pieAllocation.js').SectorAllocationData} props.data
 */
export function ConcentrationSummary({ data }) {
  const { sector_concentration: sectors, industry_concentration: industries } = data;
  if (!sectors || sectors.groups === 0) return null;
  return (
    <ul className="concentration-summary" aria-label="Concentration">
      <Row title="Sectors" data={sectors} />
      <Row title="Industries" data={industries} />
    </ul>
  );
}
