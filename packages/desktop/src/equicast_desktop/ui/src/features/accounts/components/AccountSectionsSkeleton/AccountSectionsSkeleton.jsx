import './AccountSectionsSkeleton.css';
import { HeatmapSkeleton } from '../../../../shared/components/HoldingsHeatmap/HeatmapSkeleton.jsx';
import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';
import { CardRowSkeleton } from '../CardRowSkeleton/CardRowSkeleton.jsx';

const SECTIONS = [0, 1];
const ROWS = [0, 1, 2];
const TRANSACTIONS = [0, 1, 2, 3];

/** A card with a title bar and one tall shape, such as an allocation breakdown. */
const card = (/** @type {string} */ height) => (
  <div className="profile-card account-sections-skeleton__card">
    <SkeletonBlock width="9rem" height="1.1rem" />
    <SkeletonBlock height={height} radius="12px" />
  </div>
);

/**
 * Stand-in for everything below an account's figures while its holdings load: the pies and
 * holdings lists, the allocation cards, the heatmap and the transactions. It is dropped as soon
 * as the holdings answer, so an account with none shows only what it has.
 */
export function AccountSectionsSkeleton() {
  return (
    <div role="status" aria-busy="true">
      <span className="visually-hidden">Loading holdings…</span>
      <div className="account-sections-skeleton" aria-hidden="true">
        <div className="account-sections">
          {SECTIONS.map((section) => (
            <section key={section}>
              <div className="account-section-heading">
                <SkeletonBlock width="6rem" height="1.2rem" />
              </div>
              <ul className="holding-list">
                {ROWS.map((row) => (
                  <CardRowSkeleton key={row} />
                ))}
              </ul>
            </section>
          ))}
        </div>
        {card('12rem')}
        <div className="account-sections-skeleton__row">
          {card('10rem')}
          {card('10rem')}
        </div>
        <HeatmapSkeleton />
        <div className="profile-card account-sections-skeleton__card">
          <SkeletonBlock width="8rem" height="1.1rem" />
          {TRANSACTIONS.map((row) => (
            <SkeletonBlock key={row} height="1.6rem" />
          ))}
        </div>
      </div>
    </div>
  );
}
