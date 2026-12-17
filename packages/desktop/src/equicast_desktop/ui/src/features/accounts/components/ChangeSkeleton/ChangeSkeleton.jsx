import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

/**
 * Shimmering stand-in for today's change in a heading, until the figure arrives.
 */
export function ChangeSkeleton() {
  return (
    <div className="live-price" role="status" aria-busy="true" aria-label="Today's change">
      <span className="visually-hidden">Loading today's change…</span>
      <SkeletonBlock width="8rem" height="1.8rem" />
      <SkeletonBlock width="11rem" height="0.9rem" />
    </div>
  );
}
