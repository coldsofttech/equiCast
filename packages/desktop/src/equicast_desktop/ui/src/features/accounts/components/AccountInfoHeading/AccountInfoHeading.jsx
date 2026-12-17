import '../PieHeading/PieHeading.css';
import { Icon } from '../../../../icons/Icon.jsx';
import { TodayChange } from '../TodayChange/TodayChange.jsx';

/**
 * An account's icon, name, type and vendor chips and description, with its actions on the right.
 *
 * @param {object} props
 * @param {import('../../hooks/useAccountInfo.js').AccountInfo} props.info
 * @param {import('../../hooks/useAccountToday.js').AccountToday | null} props.today Today's change.
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {(amount: number) => string} props.money
 * @param {import('react').ReactNode} [props.children] The action buttons.
 */
export function AccountInfoHeading({ info, today, hidden, money, children }) {
  return (
    <div className="page-heading">
      <div className="account-card-summary">
        <Icon name={info.icon} size={72} />
        <div>
          <h2 className="eyebrow">Account</h2>
          <h1 id="account-title" className="page-title">
            {info.name}
          </h1>
          <div className="pie-badges">
            <span className="chip">{info.account_type}</span>
            {info.vendor && <span className="chip">{info.vendor}</span>}
          </div>
          {info.description && (
            <p className="account-description" title={info.description}>
              {info.description}
            </p>
          )}
        </div>
      </div>
      <div className="pie-heading-side">
        <TodayChange today={today} hidden={hidden} money={money} />
        {children}
      </div>
    </div>
  );
}
