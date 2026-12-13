import './CompactBar.css';
import { useEffect, useState } from 'react';

/**
 * The thin bar naming what is open once the page heading has scrolled out of view, as on the
 * account and pie pages.
 *
 * @param {object} props
 * @param {import('react').RefObject<HTMLElement | null>} props.headingRef The page heading.
 * @param {import('react').ReactNode} props.name What is open, or the brand.
 * @param {import('react').ReactNode} [props.icon]
 * @param {import('react').ReactNode} [props.children] Figures, at the far end.
 */
export function CompactBar({ headingRef, name, icon, children }) {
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
    <div className="compact-bar">
      {icon}
      <span className="compact-bar-name">{name}</span>
      {children && <span className="compact-bar-end">{children}</span>}
    </div>
  );
}
