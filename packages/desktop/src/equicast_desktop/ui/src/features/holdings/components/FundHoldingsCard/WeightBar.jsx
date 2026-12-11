/**
 * A bar as long as a weight is against the largest in its list.
 * @param {{ weight: number, max: number }} props
 */
export function WeightBar({ weight, max }) {
  return (
    <span className="fund-bar" aria-hidden="true">
      <span style={{ width: `${(weight / max) * 100}%` }} />
    </span>
  );
}
