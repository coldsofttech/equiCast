import '../AccountsTable/AccountsTable.css';
import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';
import { accountColumns } from '../../utils/accountColumns.js';

/**
 * Shimmering stand-in for the accounts table, until the first page of accounts arrives.
 *
 * @param {object} props
 * @param {number} [props.count] How many placeholder rows to show.
 */
export function AccountListSkeleton({ count = 3 }) {
  return (
    <div className="accounts-table-wrap" role="status" aria-busy="true" aria-label="Accounts">
      <span className="visually-hidden">Loading accounts…</span>
      <table className="accounts-table" aria-hidden="true">
        <thead>
          <tr>
            {accountColumns.map((column) => (
              <th
                key={column.sort}
                scope="col"
                className={column.numeric ? 'accounts-table-num' : undefined}
              >
                {column.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: count }, (_, index) => (
            <tr key={index} className="accounts-table-skeleton-row">
              {accountColumns.map((column) => (
                <td key={column.sort} className={column.numeric ? 'accounts-table-num' : undefined}>
                  <SkeletonBlock width={column.sort === 'name' ? '8rem' : '4rem'} height="1.1rem" />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
