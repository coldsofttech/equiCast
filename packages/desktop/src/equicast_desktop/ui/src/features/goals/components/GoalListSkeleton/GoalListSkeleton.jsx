import './GoalListSkeleton.css';
import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

/**
 * Shimmering stand-in for the Goals list, until the goals arrive.
 *
 * @param {object} props
 * @param {number} [props.count] How many placeholder rows to show.
 */
export function GoalListSkeleton({ count = 4 }) {
  return (
    <div role="status" aria-busy="true" aria-label="Goals" className="goal-skeleton">
      <span className="visually-hidden">Loading goals…</span>
      <ul className="goal-skeleton-list" aria-hidden="true">
        {Array.from({ length: count }, (_, index) => (
          <li key={index} className="goal-skeleton-row">
            <SkeletonBlock width="1.5rem" height="1.5rem" radius="6px" />
            <div className="goal-skeleton-main">
              <SkeletonBlock width="40%" height="1.1rem" />
              <SkeletonBlock width="100%" height="0.6rem" radius="999px" />
            </div>
            <SkeletonBlock width="6rem" height="1.1rem" />
          </li>
        ))}
      </ul>
    </div>
  );
}
