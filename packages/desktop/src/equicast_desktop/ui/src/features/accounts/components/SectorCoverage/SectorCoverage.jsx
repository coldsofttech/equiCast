import './SectorCoverage.css';

/** @typedef {import('../../../../api/accounts/pieAllocation.js').SectorAllocationData} SectorData */

const REASONS = {
  no_price: 'No price',
  no_data: 'No data',
  unavailable: 'Data unavailable',
};

/** @param {number} percent */
const percentText = (percent) => {
  if (percent < 0.1) return '<0.1%';
  return `${percent.toFixed(percent >= 10 ? 0 : 1)}%`;
};

/**
 * Whether there is more to say than "every share held counts", so the strip is worth showing.
 * @param {SectorData} data
 */
export const hasCoverageNotes = ({ coverage, buckets = [], unclassified = [] }) =>
  Boolean(coverage) && (coverage.funds > 0 || buckets.length > 0 || unclassified.length > 0);

/**
 * @param {object} props
 * @param {string} props.label
 * @param {string} props.value
 * @param {'in' | 'out' | 'warn'} props.tone
 */
function Chip({ label, value, tone }) {
  return (
    <li className={`sector-coverage__chip sector-coverage__chip--${tone}`}>
      <span className="sector-coverage__label">{label}</span>
      <span className="sector-coverage__value">{value}</span>
    </li>
  );
}

/**
 * A slim strip under the sector chart: how much of it is held directly or through funds, then what
 * it leaves out (fixed income, cash, other assets and anything unclassified).
 * @param {object} props
 * @param {SectorData} props.data
 * @param {(amount: number) => string} [props.money]
 */
export function SectorCoverage({ data, money = String }) {
  if (!hasCoverageNotes(data)) return null;
  const { coverage, buckets = [], unclassified = [] } = data;
  return (
    <ul className="sector-coverage" aria-label="Sector coverage">
      {coverage.direct > 0 && (
        <Chip tone="in" label="Held directly" value={percentText(coverage.direct)} />
      )}
      {coverage.funds > 0 && (
        <Chip tone="in" label="Through funds" value={percentText(coverage.funds)} />
      )}
      {buckets.map((bucket) => (
        <Chip
          key={bucket.name}
          tone="out"
          label={bucket.name}
          value={`${money(bucket.value)} · ${percentText(bucket.percent)}`}
        />
      ))}
      {unclassified.map((item) => (
        <Chip
          key={`${item.symbol}-${item.reason}`}
          tone="warn"
          label={item.symbol}
          value={`${REASONS[item.reason] ?? item.reason}${
            item.value === null ? '' : ` · ${money(item.value)}`
          }`}
        />
      ))}
    </ul>
  );
}
