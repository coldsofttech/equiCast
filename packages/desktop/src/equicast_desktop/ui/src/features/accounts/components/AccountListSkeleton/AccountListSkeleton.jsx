import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

const STAT_LABELS = ['Total value', 'Profit / loss', 'Profit / loss %', 'Pies', 'Holdings'];

/**
 * Shimmering stand-in for the account cards, until the first page of accounts arrives.
 *
 * @param {object} props
 * @param {number} [props.count] How many placeholder cards to show.
 */
export function AccountListSkeleton({ count = 3 }) {
  return (
    <ul className="account-list" role="status" aria-busy="true" aria-label="Accounts">
      <li className="visually-hidden">Loading accounts…</li>
      {Array.from({ length: count }, (_, index) => (
        <li key={index} className="account-card" aria-hidden="true">
          <div className="account-card-summary">
            <SkeletonBlock width="1.5rem" height="1.5rem" radius="6px" />
            <SkeletonBlock width="10rem" height="1.1rem" />
          </div>
          <dl className="account-card-stats">
            {STAT_LABELS.map((label) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>
                  <SkeletonBlock width="4.5rem" height="1.1rem" />
                </dd>
              </div>
            ))}
          </dl>
        </li>
      ))}
    </ul>
  );
}
