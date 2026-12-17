import './SectionHeading.css';
import { BsChevronRight, BsPlusLg } from 'react-icons/bs';
import { Link } from 'react-router-dom';

/**
 * A Dashboard section's title with its See all link and add button.
 * @param {{ id: string, title: string, to: string, seeAll?: { to: string, label: string },
 *   addLabel: string, onAdd?: () => void }} props `seeAll` is left out when there is nothing to
 *   list; `onAdd` is left out to hide the add button.
 */
export function SectionHeading({ id, title, to, seeAll, addLabel, onAdd }) {
  return (
    <div className="section-heading">
      <h2 id={id} className="section-title">
        <Link className="section-title-link" to={to}>
          {title}
        </Link>
      </h2>
      <div className="section-heading-actions">
        {seeAll && (
          <Link className="section-heading-all" to={seeAll.to} aria-label={seeAll.label}>
            See all <BsChevronRight aria-hidden="true" />
          </Link>
        )}
        {onAdd && (
          <button
            type="button"
            className="section-heading-add"
            aria-label={addLabel}
            title={addLabel}
            onClick={onAdd}
          >
            <BsPlusLg aria-hidden="true" />
          </button>
        )}
      </div>
    </div>
  );
}
