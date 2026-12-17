import '../DetailSkeleton/DetailSkeleton.css';
import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

/** One shimmering row in the shape of a holding or pie card. */
export function CardRowSkeleton() {
  return (
    <li className="profile-card holding-item holding-position" aria-hidden="true">
      <span className="holding-main">
        <span className="instrument-name">
          <SkeletonBlock width="32px" height="32px" radius="50%" />
          <SkeletonBlock width="9rem" height="1rem" />
        </span>
        <SkeletonBlock width="5rem" height="0.8rem" />
      </span>
      <span className="holding-figures detail-skeleton__figures">
        <SkeletonBlock width="5.5rem" height="1rem" />
        <SkeletonBlock width="7rem" height="0.8rem" />
      </span>
    </li>
  );
}
