import { Icon } from '../../../../icons/Icon.jsx';
import { profitClass } from '../../../../utils/profit.js';

/**
 * The account's name and figures, kept in view once its heading has scrolled away.
 *
 * @param {object} props
 * @param {{ name: string, icon: string, account_type: string, vendor?: string, value: number,
 *   profit: number, profit_pct: number, unpriced_count: number }} props.account
 * @param {boolean} props.hidden
 * @param {import('react').ReactNode} [props.risk] The risk chip.
 * @param {(amount: number) => string} props.money
 */
export function AccountCompactHeader({ account, hidden, money, risk }) {
  const pricing = account.unpriced_count > 0;
  const sign = account.profit < 0 ? '-' : '+';
  return (
    <div className="account-compact">
      <Icon name={account.icon} size={28} />
      <span className="account-compact-name">{account.name}</span>
      <span className="chip">{account.account_type}</span>
      {account.vendor && <span className="chip">{account.vendor}</span>}
      {risk}
      <span className="account-compact-figures">
        <strong>{hidden ? '••••••' : money(account.value)}</strong>
        <span className={profitClass(pricing ? 0 : account.profit, 'muted')}>
          {hidden
            ? '••••'
            : pricing
              ? 'Loading…'
              : `${sign}${money(Math.abs(account.profit))} (${sign}${Math.abs(account.profit_pct).toFixed(1)}%)`}
        </span>
      </span>
    </div>
  );
}
