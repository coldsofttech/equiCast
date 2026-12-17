import '../DetailSkeleton/DetailSkeleton.css';
import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

const TILES = [0, 1, 2, 3, 4];

/**
 * The row of headline figures and the highlights line as shimmering shapes, shown until each
 * answers.
 *
 * @param {object} props
 * @param {'figures' | 'highlights'} props.kind
 * @param {string} props.label What is loading, read out to assistive technology.
 */
export function MetricsSkeleton({ kind, label }) {
  return (
    <div role="status" aria-busy="true">
      <span className="visually-hidden">{label}</span>
      {kind === 'figures' ? (
        <div className="detail-skeleton__tiles" aria-hidden="true">
          {TILES.map((tile) => (
            <div key={tile} className="profile-card detail-skeleton__tile">
              <SkeletonBlock width="55%" height="0.8rem" />
              <SkeletonBlock width="75%" height="1.4rem" />
            </div>
          ))}
        </div>
      ) : (
        <div aria-hidden="true">
          <SkeletonBlock width="min(36rem, 90%)" height="1rem" />
        </div>
      )}
    </div>
  );
}
