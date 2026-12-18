import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

const HEADINGS = ['Date', 'Account', 'Holdings', 'Transactions', 'Total value'];

/**
 * Shimmering stand-in for the imports table, until the first page of imports arrives.
 *
 * @param {object} props
 * @param {number} [props.rows] How many placeholder rows to show.
 */
export function ImportTransactionsSkeleton({ rows = 3 }) {
  return (
    <section className="import-transactions" role="status" aria-busy="true" aria-label="Imports">
      <span className="visually-hidden">Loading imports…</span>
      <div className="screener-table-wrap" aria-hidden="true">
        <table className="screener-table import-table">
          <thead>
            <tr>
              {HEADINGS.map((title, index) => (
                <th key={title} scope="col" className={index > 1 ? 'num' : undefined}>
                  {title}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: rows }, (_, row) => (
              <tr key={row}>
                {HEADINGS.map((title, index) => (
                  <td key={title} className={index > 1 ? 'num' : undefined}>
                    <SkeletonBlock width={index === 0 ? '10rem' : '4.5rem'} height="1.1rem" />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
