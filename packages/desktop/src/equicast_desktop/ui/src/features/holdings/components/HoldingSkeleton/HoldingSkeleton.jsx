import './HoldingSkeleton.css';
import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

const CHIPS = ['5rem', '3.5rem', '4rem', '6rem'];
const FIGURES = [0, 1, 2, 3, 4];
const PERIODS = [0, 1, 2, 3, 4, 5, 6];
const ROWS = [0, 1, 2];

/** A card with a title bar and rows of shimmering text. */
function TextCard({ rows = ROWS }) {
  return (
    <div className="profile-card holding-skeleton__card">
      <SkeletonBlock width="8rem" height="1.1rem" />
      {rows.map((row) => (
        <SkeletonBlock key={row} height="0.9rem" />
      ))}
    </div>
  );
}

/**
 * What a holding page looks like before its first answer: the heading with its chips, the figures,
 * the price chart, the news, the growth, rating and stats cards, and the lists below, as shimmering
 * shapes, so the page appears at once and each part fills in.
 *
 * @param {object} props
 * @param {string} props.label What is loading, read out to assistive technology.
 */
export function HoldingSkeleton({ label }) {
  return (
    <section className="profile holding-skeleton" role="status" aria-busy="true">
      <span className="visually-hidden">{label}</span>
      <div className="holding-skeleton__heading" aria-hidden="true">
        <SkeletonBlock width="72px" height="72px" radius="20px" />
        <div className="holding-skeleton__title">
          <SkeletonBlock width="5rem" height="0.8rem" />
          <SkeletonBlock width="min(20rem, 60vw)" height="2rem" />
          <div className="holding-skeleton__chips">
            {CHIPS.map((width) => (
              <SkeletonBlock key={width} width={width} height="1.5rem" radius="999px" />
            ))}
          </div>
        </div>
      </div>
      <div className="holding-skeleton__figures" aria-hidden="true">
        {FIGURES.map((figure) => (
          <div key={figure} className="holding-skeleton__figure">
            <SkeletonBlock width="55%" height="0.8rem" />
            <SkeletonBlock width="75%" height="1.4rem" />
          </div>
        ))}
      </div>
      <div className="profile-card holding-skeleton__card" aria-hidden="true">
        <div className="holding-skeleton__periods">
          {PERIODS.map((period) => (
            <SkeletonBlock key={period} width="2.6rem" height="1.6rem" radius="999px" />
          ))}
        </div>
        <SkeletonBlock height="16rem" radius="12px" />
      </div>
      <div aria-hidden="true">
        <TextCard />
      </div>
      <div className="holding-skeleton__split" aria-hidden="true">
        <div className="holding-skeleton__column">
          <TextCard />
          <TextCard />
        </div>
        <div className="holding-skeleton__column">
          <TextCard rows={[0, 1, 2, 3, 4, 5]} />
        </div>
      </div>
      <div className="holding-skeleton__column" aria-hidden="true">
        <TextCard />
        <TextCard rows={[0, 1, 2, 3]} />
      </div>
    </section>
  );
}
