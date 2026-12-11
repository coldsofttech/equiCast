import { WeightBar } from './WeightBar.jsx';

/**
 * The fund's sectors as horizontal bars, in the order given (largest first).
 * @param {{ sectors: { sector: string, weight: number }[] }} props
 */
export function SectorWeights({ sectors }) {
  const max = Math.max(...sectors.map((sector) => sector.weight));
  return (
    <ul className="fund-list">
      {sectors.map(({ sector, weight }) => (
        <li key={sector} className="fund-row fund-row-sector">
          <span className="fund-name">{sector}</span>
          <WeightBar weight={weight} max={max} />
          <span className="fund-weight">{weight.toFixed(2)}%</span>
        </li>
      ))}
    </ul>
  );
}
