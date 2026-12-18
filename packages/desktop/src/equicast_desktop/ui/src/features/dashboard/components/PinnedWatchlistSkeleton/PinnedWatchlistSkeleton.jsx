import './PinnedWatchlistSkeleton.css';
import config from '../../../../config/config.js';
import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

const { dashboardRows } = config.watchlists;

/**
 * Shimmering stand-in for the Dashboard's watchlist rows, until they arrive.
 *
 * @param {object} props
 * @param {string} props.label What is loading, read out to screen readers.
 */
export function PinnedWatchlistRowsSkeleton({ label }) {
  return (
    <div role="status" aria-busy="true" aria-label={label} className="pinned-skeleton-rows">
      <span className="visually-hidden">{label}</span>
      <div aria-hidden="true" className="pinned-skeleton-table">
        {Array.from({ length: dashboardRows }, (_, index) => (
          <div key={index} className="pinned-skeleton-row">
            <SkeletonBlock width="1.5rem" height="1.5rem" radius="6px" />
            <div className="pinned-skeleton-name">
              <SkeletonBlock width="40%" height="1rem" />
              <SkeletonBlock width="65%" height="0.8rem" />
            </div>
            <SkeletonBlock width="4rem" height="1rem" />
            <SkeletonBlock width="3rem" height="1rem" />
            <SkeletonBlock width="5rem" height="1.4rem" />
          </div>
        ))}
      </div>
    </div>
  );
}

/**
 * Shimmering stand-in for the whole Dashboard watchlist card, tabs included.
 */
export function PinnedWatchlistSkeleton() {
  return (
    <div className="pinned-card">
      <div className="pinned-switch" aria-hidden="true">
        <span className="pinned-skeleton-tab">
          <SkeletonBlock width="5rem" height="1.1rem" />
        </span>
      </div>
      <div className="pinned-panel">
        <PinnedWatchlistRowsSkeleton label="Loading watchlists…" />
      </div>
    </div>
  );
}
