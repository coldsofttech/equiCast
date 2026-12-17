import { SkeletonBlock } from '../SkeletonBlock/SkeletonBlock.jsx';

const ROWS = 5;

/** Shimmering rows in the shape of the transactions list, shown while it loads. */
export function TransactionsSkeleton() {
  return (
    <div role="status" className="transactions-skeleton">
      <span className="visually-hidden">Loading transactions…</span>
      <div aria-hidden="true">
        {Array.from({ length: ROWS }, (_, index) => (
          <div className="transactions-skeleton__row" key={index}>
            <SkeletonBlock width="5rem" height="0.9rem" />
            <SkeletonBlock width="3.5rem" height="0.9rem" />
            <SkeletonBlock width="4rem" height="0.9rem" />
            <SkeletonBlock width="5rem" height="0.9rem" />
          </div>
        ))}
      </div>
    </div>
  );
}
