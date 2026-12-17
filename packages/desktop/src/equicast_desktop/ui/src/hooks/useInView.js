import { useEffect, useState } from 'react';
import config from '../config/config.js';

/**
 * Whether an element has come near the viewport, so work for it can wait until then. It stays true
 * once it has, so what was loaded is not thrown away when the element scrolls out of view again.
 *
 * @param {string} [rootMargin] How far outside the viewport counts as near.
 * @returns {[(node: Element | null) => void, boolean]} A ref callback for the element, and
 *   whether it has been near. Without `IntersectionObserver` it is true straight away.
 */
export function useInView(rootMargin = config.lazyLoad.rootMargin) {
  const [node, setNode] = useState(/** @type {Element | null} */ (null));
  const [seen, setSeen] = useState(typeof IntersectionObserver === 'undefined');
  useEffect(() => {
    if (seen || !node) return undefined;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) setSeen(true);
      },
      { rootMargin },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [node, seen, rootMargin]);
  return [setNode, seen];
}
