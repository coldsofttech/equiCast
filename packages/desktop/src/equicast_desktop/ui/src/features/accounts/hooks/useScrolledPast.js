import { useEffect, useRef, useState } from 'react';

/**
 * Whether an element has scrolled out of view, so a compact header can take its place.
 *
 * @returns {[import('react').RefObject<HTMLDivElement | null>, boolean]} The ref to put on the
 *   element, and whether it is out of view.
 */
export function useScrolledPast() {
  const ref = useRef(/** @type {HTMLDivElement | null} */ (null));
  const [past, setPast] = useState(false);

  useEffect(() => {
    const node = ref.current;
    if (!node || typeof IntersectionObserver === 'undefined') return undefined;
    const observer = new IntersectionObserver(([entry]) => setPast(!entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  return [ref, past];
}
