import { SkeletonBlock } from '../SkeletonBlock/SkeletonBlock.jsx';

/**
 * Shimmering stand-in for the holdings heatmap while the account's market data is still loading.
 */
export function HeatmapSkeleton() {
  return (
    <section
      className="holdings-heatmap-card profile-card"
      role="status"
      aria-busy="true"
      aria-label="Holdings heatmap"
    >
      <span className="visually-hidden">Loading the holdings heatmap…</span>
      <SkeletonBlock width="10rem" height="1.2rem" />
      <SkeletonBlock height="14rem" radius="12px" />
    </section>
  );
}
