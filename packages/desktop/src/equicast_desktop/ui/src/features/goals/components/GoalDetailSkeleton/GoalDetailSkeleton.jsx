import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

/** Shimmering stand-in for the Goal page, until the goal arrives. */
export function GoalDetailSkeleton() {
  return (
    <section className="profile" role="status" aria-busy="true" aria-label="Goal">
      <span className="visually-hidden">Loading goal…</span>
      <div aria-hidden="true">
        <div className="page-heading">
          <div className="account-card-summary">
            <SkeletonBlock width="3.5rem" height="3.5rem" radius="12px" />
            <div>
              <SkeletonBlock width="4rem" height="0.8rem" />
              <SkeletonBlock width="12rem" height="2rem" />
              <SkeletonBlock width="9rem" height="1.4rem" radius="999px" />
            </div>
          </div>
        </div>
        <SkeletonBlock height="3.5rem" radius="12px" />
        <div className="goal-layout">
          <SkeletonBlock height="9rem" radius="12px" />
          <SkeletonBlock height="18rem" radius="12px" />
        </div>
      </div>
    </section>
  );
}
