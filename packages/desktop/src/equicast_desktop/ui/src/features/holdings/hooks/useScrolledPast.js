import { useEffect, useState } from 'react';

/**
 * Whether the element has scrolled out of view.
 * @param {import('react').RefObject<Element | null>} ref
 * @param {unknown} ready Changes once the element is on the page, so it can be watched.
 * @returns {boolean}
 */
export function useScrolledPast(ref, ready) {
  const [past, setPast] = useState(false);
  useEffect(() => {
    const node = ref.current;
    if (!node) return undefined;
    const observer = new IntersectionObserver(([entry]) => setPast(!entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, [ref, ready]);
  return past;
}
