/**
 * How many rows of each kind that is not a trade the file had.
 *
 * @param {{ skipped: [string, number][] }} props
 */
export function SkippedTable({ skipped }) {
  return (
    <table className="screener-table import-table" aria-label="Rows that are not trades">
      <thead>
        <tr>
          <th scope="col">Action</th>
          <th scope="col" className="num">
            Rows
          </th>
        </tr>
      </thead>
      <tbody>
        {skipped.map(([action, rows]) => (
          <tr key={action}>
            <td>{action}</td>
            <td className="num">{rows}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
