import '../PieHeading/PieHeading.css';
import { BsPencil, BsTrash, BsUpload } from 'react-icons/bs';
import { TodayChange } from '../TodayChange/TodayChange.jsx';
import { Icon } from '../../../../icons/Icon.jsx';
import { GoalStrip } from '../../../../shared/components/GoalStrip/GoalStrip.jsx';

/**
 * The account's icon, name and chips, with today's change and the page actions on the right.
 *
 * @param {object} props
 * @param {import('react').Ref<HTMLDivElement>} props.headingRef
 * @param {{ name: string, description: string, icon: string, account_type: string, vendor: string }} props.account
 * @param {import('../../hooks/usePieSummary.js').PieSummary | null} props.summary
 * @param {import('react').ReactNode} [props.risk] The risk chip.
 * @param {boolean} props.hidden Whether balances are hidden.
 * @param {(amount: number) => string} props.money
 * @param {boolean} props.importing Whether an import is under way.
 * @param {() => void} props.onImport
 * @param {() => void} props.onDelete
 * @param {() => void} props.onEdit
 */
export function AccountHeading({
  headingRef,
  account,
  risk,
  summary,
  hidden,
  money,
  importing,
  onImport,
  onDelete,
  onEdit,
}) {
  return (
    <>
      <div className="page-heading" ref={headingRef}>
        <div className="account-card-summary">
          <Icon name={account.icon} size={72} />
          <div>
            <h2 className="eyebrow">Account</h2>
            <h1 id="account-title" className="page-title">
              {account.name}
            </h1>
            <div className="pie-badges">
              <span className="chip">{account.account_type}</span>
              {account.vendor && <span className="chip">{account.vendor}</span>}
              {risk}
            </div>
            {account.description && (
              <p className="account-description" title={account.description}>
                {account.description}
              </p>
            )}
          </div>
        </div>
        <div className="pie-heading-side">
          <TodayChange today={summary} hidden={hidden} money={money} />
          <div className="account-actions">
            <button
              type="button"
              className="icon-button"
              aria-label="Import holdings"
              title="Import holdings"
              disabled={importing}
              onClick={onImport}
            >
              <BsUpload aria-hidden="true" />
            </button>
            <button
              type="button"
              className="icon-button icon-button-danger"
              aria-label="Delete account"
              title="Delete account"
              onClick={onDelete}
            >
              <BsTrash aria-hidden="true" />
            </button>
            <button
              type="button"
              className="icon-button"
              aria-label="Edit account"
              title="Edit account"
              onClick={onEdit}
            >
              <BsPencil aria-hidden="true" />
            </button>
          </div>
        </div>
      </div>
      <GoalStrip accountId={account.id} hidden={hidden} />
    </>
  );
}
