import './CompactBar.css';
import { useEffect, useState } from 'react';
import { Icon } from '../../../../icons/Icon.jsx';

/**
 * The thin bar naming the open list once the page heading has scrolled out of view, as on the
 * account and pie pages.
 * @param {object} props
 * @param {import('react').RefObject<HTMLElement | null>} props.headingRef The page heading.
 * @param {string} props.name The open list.
 * @param {string | null} [props.icon]
 * @param {number | null} [props.count] How many instruments it holds.
 */
export function CompactBar({ headingRef, name, icon, count }) {
  const [shown, setShown] = useState(false);

  useEffect(() => {
    const node = headingRef.current;
    if (!node || !window.IntersectionObserver) return undefined;
    const observer = new IntersectionObserver(([entry]) => setShown(!entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, [headingRef]);

  if (!shown) return null;
  return (
    <div className="watchlists-compact">
      {icon && <Icon name={icon} size={28} />}
      <span className="watchlists-compact-name">{name}</span>
      {count != null && (
        <span className="watchlists-compact-count muted">
          {count} {count === 1 ? 'instrument' : 'instruments'}
        </span>
      )}
    </div>
  );
}
