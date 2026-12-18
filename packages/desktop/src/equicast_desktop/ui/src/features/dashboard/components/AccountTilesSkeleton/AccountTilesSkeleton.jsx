import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

/**
 * Shimmering stand-in for the Dashboard's account tiles, until the accounts arrive.
 *
 * @param {object} props
 * @param {number} props.count How many placeholder tiles to show.
 */
export function AccountTilesSkeleton({ count }) {
  return (
    <div role="status" aria-busy="true" aria-label="Accounts">
      <span className="visually-hidden">Loading accounts…</span>
      <ul className="account-tiles" aria-hidden="true">
        {Array.from({ length: count }, (_, index) => (
          <li key={index} className="account-tile">
            <div className="account-tile-head">
              <SkeletonBlock width="1.5rem" height="1.5rem" radius="6px" />
              <SkeletonBlock width="6rem" height="1.1rem" />
            </div>
            <SkeletonBlock width="3.5rem" height="1.2rem" radius="999px" />
            <SkeletonBlock width="70%" height="1.8rem" />
            <div className="account-tile-footer">
              <SkeletonBlock width="45%" height="0.9rem" />
              <SkeletonBlock width="25%" height="0.9rem" />
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
