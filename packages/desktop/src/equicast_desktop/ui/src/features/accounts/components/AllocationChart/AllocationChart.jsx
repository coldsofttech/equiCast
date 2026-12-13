import './AllocationChart.css';

/** The colour of the slice at `index`, spread around the hue wheel so neighbours differ. */
export const sliceColor = (/** @type {number} */ index) =>
  `hsl(${(index * 47 + 250) % 360} 70% 62%)`;

/** Circle radius that makes the circumference 100, so a stroke length is a percentage. */
const RADIUS = 15.9155;

/**
 * A light donut of the pie's allocations. Whatever is not allocated yet shows as a muted slice.
 *
 * @param {object} props
 * @param {{ symbol: string, pct: number }[]} props.slices Allocations in percent, in row order.
 */
export function AllocationChart({ slices }) {
  const total = slices.reduce((sum, slice) => sum + slice.pct, 0);
  const scale = total > 100 ? 100 / total : 1;
  const arcs = slices.map((slice, index) => ({
    ...slice,
    length: slice.pct * scale,
    // Each arc starts where the ones before it end.
    start: slices.slice(0, index).reduce((sum, before) => sum + before.pct * scale, 0),
    color: sliceColor(index),
  }));

  return (
    <svg
      className="allocation-chart"
      viewBox="0 0 42 42"
      role="img"
      aria-label={
        slices.length === 0
          ? 'No allocations'
          : `Allocations: ${slices.map((s) => `${s.symbol} ${s.pct.toFixed(2)}%`).join(', ')}`
      }
    >
      <circle className="allocation-chart-rest" cx="21" cy="21" r={RADIUS} />
      {arcs
        .filter((arc) => arc.length > 0)
        .map((arc) => (
          <circle
            key={arc.symbol}
            cx="21"
            cy="21"
            r={RADIUS}
            fill="none"
            stroke={arc.color}
            strokeWidth="5"
            strokeDasharray={`${arc.length} ${100 - arc.length}`}
            strokeDashoffset={25 - arc.start}
          >
            <title>{`${arc.symbol} ${arc.pct.toFixed(2)}%`}</title>
          </circle>
        ))}
      <text className="allocation-chart-total" x="21" y="22.5" textAnchor="middle">
        {Math.min(total, 999).toFixed(0)}%
      </text>
    </svg>
  );
}
