import './AccountsTable.css';
import { Link } from 'react-router-dom';
import { Icon } from '../../../../icons/Icon.jsx';
import { profitClass } from '../../../../utils/profit.js';
import { accountColumns } from '../../utils/accountColumns.js';

/**
 * @param {object} props
 * @param {import('../../hooks/useAccountsPage.js').Account[]} props.accounts
 * @param {{ sort: string, order: 'asc' | 'desc' }} props.sorting
 * @param {(column: string) => void} props.onSort
 * @param {boolean} props.hidden Hide the money figures.
 * @param {(amount: number) => string} props.money
 */
export function AccountsTable({ accounts, sorting, onSort, hidden, money }) {
  return (
    <div className="accounts-table-wrap">
      <table className="accounts-table">
        <caption className="sr-only">Your accounts, sortable by column</caption>
        <thead>
          <tr>
            {accountColumns.map((column) => {
              const active = sorting.sort === column.sort;
              const ariaSort = active
                ? sorting.order === 'asc'
                  ? 'ascending'
                  : 'descending'
                : 'none';
              return (
                <th
                  key={column.sort}
                  scope="col"
                  aria-sort={ariaSort}
                  className={column.numeric ? 'accounts-table-num' : undefined}
                >
                  <button type="button" onClick={() => onSort(column.sort)}>
                    {column.label}
                    <span aria-hidden="true" className="accounts-table-arrow">
                      {active ? (sorting.order === 'asc' ? '▲' : '▼') : ''}
                    </span>
                  </button>
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {accounts.map((account) => {
            const sign = account.profit < 0 ? '-' : '+';
            const loss = profitClass(account.profit);
            return (
              <tr key={account.id}>
                <td>
                  <span className="accounts-table-name">
                    <Icon name={account.icon} />
                    <Link className="accounts-table-link" to={`/accounts/${account.id}`}>
                      <strong>{account.name}</strong>
                    </Link>
                  </span>
                </td>
                <td>
                  <span className="chip">{account.account_type}</span>
                </td>
                <td>{account.vendor && <span className="chip">{account.vendor}</span>}</td>
                <td className="accounts-table-num">{hidden ? '••••••' : money(account.value)}</td>
                <td className={`accounts-table-num ${loss}`}>
                  {hidden ? '••••••' : `${sign}${money(Math.abs(account.profit))}`}
                </td>
                <td className={`accounts-table-num ${loss}`}>
                  {hidden ? '••••' : `${sign}${Math.abs(account.profit_pct).toFixed(1)}%`}
                </td>
                <td className="accounts-table-num">{account.pies_count}</td>
                <td className="accounts-table-num">{account.holdings_count}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
