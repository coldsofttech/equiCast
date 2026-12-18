import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';
import { changeText } from '../../../../utils/format.js';
import { profitClass } from '../../../../utils/profit.js';

/**
 * The accounts page's title and the overall figures, kept in view once its heading has scrolled
 * away.
 *
 * @param {object} props
 * @param {import('../../hooks/useAccountsTotals.js').Totals | null} props.totals Null while loading.
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {(amount: number) => string} props.money
 */
export function AccountsCompactHeader({ totals, hidden, money }) {
  return (
    <div className="account-compact">
      <span className="account-compact-name">Accounts</span>
      <span className="account-compact-figures">
        {totals ? (
          <>
            <strong>{hidden ? '••••••' : money(totals.value)}</strong>
            <span className={profitClass(totals.profit, 'muted')}>
              {hidden ? '••••' : changeText(money, totals.profit, totals.profit_pct)}
            </span>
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
