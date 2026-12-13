/**
 * The split between asset classes as one stacked bar; the legend carries the figures.
 * @param {{ allocation: { stocks: number, bonds: number, cash: number, other: number } }} props
 */
export function AllocationBar({ allocation }) {
  const { stocks, bonds, cash, other } = allocation;
  const parts = [
    { key: 'stocks', label: 'Stocks', share: stocks },
    { key: 'bonds', label: 'Bonds', share: bonds },
    { key: 'cash', label: 'Cash', share: cash },
    { key: 'other', label: 'Other', share: other },
  ].filter((part) => part.share > 0);
  return (
    <div className="fund-allocation">
      <div className="fund-allocation-bar" aria-hidden="true">
        {parts.map(({ key, share }) => (
          <span key={key} className={`fund-${key}`} style={{ width: `${share}%` }} />
        ))}
      </div>
      <ul className="fund-legend" aria-label="Asset allocation">
        {parts.map(({ key, label, share }) => (
          <li key={key}>
            <span className={`fund-dot fund-${key}`} aria-hidden="true" />
            {label} <strong>{share.toFixed(1)}%</strong>
          </li>
        ))}
      </ul>
    </div>
  );
}
