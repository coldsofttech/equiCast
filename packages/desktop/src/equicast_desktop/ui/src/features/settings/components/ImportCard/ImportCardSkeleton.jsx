import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

/** Shimmering stand-in for the import form, until the accounts arrive. */
export function ImportCardSkeleton() {
  return (
    <div role="status" aria-busy="true" aria-label="Import positions">
      <span className="visually-hidden">Loading accounts…</span>
      <div aria-hidden="true">
        <SkeletonBlock height="1rem" />
        <br />
        <SkeletonBlock width="70%" height="1rem" />
        <br />
        <SkeletonBlock width="6rem" height="1rem" />
        <br />
        <SkeletonBlock height="2.75rem" radius="10px" />
        <br />
        <SkeletonBlock width="6rem" height="2.75rem" radius="10px" />
      </div>
    </div>
  );
}
