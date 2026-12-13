import { WeightBar } from './WeightBar.jsx';

/**
 * The largest holdings, largest first, and how much of the fund they make up together.
 * @param {{ holdings: { symbol: string, name: string, weight: number }[] }} props
 */
export function TopHoldings({ holdings }) {
  const total = holdings.reduce((sum, holding) => sum + holding.weight, 0);
  const max = Math.max(...holdings.map((holding) => holding.weight));
  return (
    <>
      <p className="fund-total muted">
        Top {holdings.length} = {total.toFixed(1)}% of fund
      </p>
      <ol className="fund-list">
        {holdings.map((holding, index) => (
          <li key={holding.symbol || holding.name} className="fund-row">
            <span className="fund-rank muted">{index + 1}</span>
            <span className="fund-name">
              {holding.name}
              {holding.symbol && <strong className="fund-symbol">{holding.symbol}</strong>}
            </span>
            <WeightBar weight={holding.weight} max={max} />
            <span className="fund-weight">{holding.weight.toFixed(2)}%</span>
          </li>
        ))}
      </ol>
    </>
  );
}
