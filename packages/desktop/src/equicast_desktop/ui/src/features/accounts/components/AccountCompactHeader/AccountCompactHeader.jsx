import { Icon } from '../../../../icons/Icon.jsx';
import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';
import { changeText } from '../../../../utils/format.js';
import { profitClass } from '../../../../utils/profit.js';

/**
 * The account's name and figures, kept in view once its heading has scrolled away.
 *
 * @param {object} props
 * @param {{ name: string, icon: string, account_type: string, vendor?: string }} props.account
 * @param {import('../../hooks/usePricedFetch.js').PricedState<{ value: number, profit: number,
 *   profit_pct: number, unpriced_count: number }>} props.metrics The headline figures.
 * @param {boolean} props.hidden
 * @param {import('react').ReactNode} [props.risk] The risk chip.
 * @param {(amount: number) => string} props.money
 */
export function AccountCompactHeader({ account, metrics, hidden, money, risk }) {
  const { data, gaveUp } = metrics;
  const pricing = Boolean(data && data.unpriced_count > 0 && !gaveUp);
  return (
    <div className="account-compact">
      <Icon name={account.icon} size={28} />
      <span className="account-compact-name">{account.name}</span>
      <span className="chip">{account.account_type}</span>
      {account.vendor && <span className="chip">{account.vendor}</span>}
      {risk}
      <span className="account-compact-figures">
        {data ? (
          <>
            <strong>{hidden ? '••••••' : money(data.value)}</strong>
            {pricing && !hidden ? (
              <span role="status" aria-busy="true">
                <span className="visually-hidden">Loading profit / loss…</span>
                <SkeletonBlock width="9rem" height="1rem" />
              </span>
            ) : (
              <span className={profitClass(data.profit, 'muted')}>
                {hidden ? '••••' : changeText(money, data.profit, data.profit_pct)}
              </span>
            )}
          </>
        ) : (
          <span role="status" aria-busy="true">
            <span className="visually-hidden">Loading figures…</span>
            <SkeletonBlock width="8rem" height="1rem" />
          </span>
        )}
      </span>
    </div>
  );
}
