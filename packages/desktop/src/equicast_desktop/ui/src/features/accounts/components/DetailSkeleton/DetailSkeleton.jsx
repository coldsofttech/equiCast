import './DetailSkeleton.css';
import { SkeletonBlock } from '../../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

const TILES = [0, 1, 2, 3, 4, 5];
const CARDS = [0, 1, 2];

/** One shimmering row in the shape of a holding or pie card. */
function CardRow() {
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

/**
 * What an account or pie page looks like before its first answer: the title bar, the row of
 * figures and the cards, as shimmering shapes, so the page appears at once and fills in.
 * @param {object} props
 * @param {string} props.label What is loading, read out to assistive technology.
 * @param {number} [props.sections] How many card lists to show: two for an account, one for a pie.
 */
export function DetailSkeleton({ label, sections = 2 }) {
  return (
    <section className="profile detail-skeleton" role="status" aria-busy="true">
      <span className="visually-hidden">{label}</span>
      <div className="page-heading" aria-hidden="true">
        <div className="account-card-summary">
          <SkeletonBlock width="72px" height="72px" radius="20px" />
          <div className="detail-skeleton__title">
            <SkeletonBlock width="5rem" height="0.8rem" />
            <SkeletonBlock width="min(18rem, 60vw)" height="2rem" />
            <SkeletonBlock width="8rem" height="1.4rem" radius="999px" />
          </div>
        </div>
        <div className="detail-skeleton__side">
          <SkeletonBlock width="9rem" height="1.8rem" />
          <SkeletonBlock width="12rem" height="0.9rem" />
        </div>
      </div>
      <div className="detail-skeleton__tiles" aria-hidden="true">
        {TILES.map((tile) => (
          <div key={tile} className="profile-card detail-skeleton__tile">
            <SkeletonBlock width="55%" height="0.8rem" />
            <SkeletonBlock width="75%" height="1.4rem" />
          </div>
        ))}
      </div>
      <div className="account-sections" aria-hidden="true">
        {Array.from({ length: sections }, (_, section) => (
          <section key={section}>
            <div className="account-section-heading">
              <SkeletonBlock width="6rem" height="1.2rem" />
            </div>
            <ul className="holding-list">
              {CARDS.map((card) => (
                <CardRow key={card} />
              ))}
            </ul>
          </section>
        ))}
      </div>
    </section>
  );
}
