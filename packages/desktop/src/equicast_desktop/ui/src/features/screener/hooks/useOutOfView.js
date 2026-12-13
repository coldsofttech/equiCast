import { useEffect, useRef, useState } from 'react';

/**
 * Whether the element on `ref` has scrolled out of view, for a slim copy of it to take its place.
 * @returns {[import('react').RefObject<any>, boolean]}
 */
export function useOutOfView() {
  const ref = useRef(null);
  const [out, setOut] = useState(false);

  useEffect(() => {
    const node = ref.current;
    if (!node) return undefined;
    const observer = new IntersectionObserver(([entry]) => setOut(!entry.isIntersecting));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  return [ref, out];
}
