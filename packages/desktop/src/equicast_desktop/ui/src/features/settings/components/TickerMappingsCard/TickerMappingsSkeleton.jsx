import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

/**
 * Shimmering stand-in for the mappings table, until the mappings arrive.
 *
 * @param {object} props
 * @param {number} [props.rows] How many placeholder rows to show.
 */
export function TickerMappingsSkeleton({ rows = 5 }) {
  return (
    <div role="status" aria-busy="true" aria-label="Ticker mappings">
      <span className="visually-hidden">Loading ticker mappings…</span>
      <table className="screener-table import-table" aria-hidden="true">
        <thead>
          <tr>
            <th scope="col">In your file</th>
            <th scope="col">Symbol</th>
            <th scope="col">Actions</th>
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: rows }, (_, row) => (
            <tr key={row}>
              <td>
                <SkeletonBlock width="8rem" height="1.1rem" />
              </td>
              <td>
                <SkeletonBlock height="2.5rem" radius="10px" />
              </td>
              <td>
                <SkeletonBlock width="5rem" height="2.5rem" radius="10px" />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
