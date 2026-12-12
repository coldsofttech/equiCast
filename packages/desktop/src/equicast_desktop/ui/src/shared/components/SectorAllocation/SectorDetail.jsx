import { roundedPercents } from '../../../utils/percent.js';
import { BarRow } from './BarRow.jsx';

/**
 * What is in one sector: the holdings behind it, then its industries.
 * @param {object} props
 * @param {import('./SectorAllocation.jsx').Group} props.sector
 * @param {(amount: number) => string} props.money
 */
export function SectorDetail({ sector, money }) {
  const { name, contributors = [], industries = [] } = sector;
  const shares = roundedPercents(contributors.map(({ value }) => value));
  return (
    <div className="sector-allocation__rows sector-allocation__detail">
      {contributors.length > 0 && (
        <>
          <p className="sector-allocation__hint">What makes up {name}</p>
          {contributors.map((held, index) => (
            <BarRow
              key={`${held.symbol}-${held.via_fund}`}
              name={held.symbol}
              note={`${held.via_fund ? 'fund' : 'direct'} · ${money(held.value)}`}
              percent={held.percent}
              shown={shares.at(index)}
              light
            />
          ))}
        </>
      )}
      {industries.length > 0 && (
        <>
          <p className="sector-allocation__hint">{name} industries (direct stocks)</p>
          {industries.map((industry) => (
            <BarRow
              key={industry.name}
              name={industry.name}
              percent={industry.percent}
              shown={industry.rounded_percent}
              light
            />
          ))}
        </>
      )}
    </div>
  );
}
