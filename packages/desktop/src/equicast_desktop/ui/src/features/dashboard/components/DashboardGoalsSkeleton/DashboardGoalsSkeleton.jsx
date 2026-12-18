import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

/**
 * Shimmering stand-in for the Dashboard's goals, until they arrive.
 *
 * @param {object} props
 * @param {number} props.count How many placeholder goals to show.
 */
export function DashboardGoalsSkeleton({ count }) {
  return (
    <div role="status" aria-busy="true" aria-label="Goals">
      <span className="visually-hidden">Loading goals…</span>
      <ul className="dashboard-goals" aria-hidden="true">
        {Array.from({ length: count }, (_, index) => (
          <li key={index}>
            <div className="dashboard-goals-title">
              <SkeletonBlock width="1.5rem" height="1.5rem" radius="6px" />
              <SkeletonBlock width="6rem" height="1.1rem" />
            </div>
            <SkeletonBlock width="4rem" height="1.2rem" radius="999px" />
            <SkeletonBlock width="100%" height="0.6rem" radius="999px" />
            <div className="dashboard-goals-footer">
              <SkeletonBlock width="35%" height="0.9rem" />
              <SkeletonBlock width="25%" height="0.9rem" />
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
