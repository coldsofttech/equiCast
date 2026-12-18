import { useEffect, useRef } from 'react';
import { useLocation } from 'react-router-dom';
import { leavePage } from '../../../api/core/index.js';

/** The route of a hash address, without its query. */
function hashPath() {
  return window.location.hash.replace(/^#/, '').split(/[?#]/)[0];
}

/**
 * Cancels the loads of the page being left. The route commits only after the next page's code has
 * loaded, so the old page would keep its requests running meanwhile and slow that load down. It
 * therefore cancels as soon as the address changes, and again when the route commits. A cleanup
 * runs before the next page's effects start their own requests, so only the old page's calls are
 * stopped. An address change seen after its route has already committed is ignored, so it cannot
 * cancel the page that just opened. Renders nothing.
 */
export function CancelOnLeave() {
  const { pathname } = useLocation();
  const committed = useRef(pathname);
  useEffect(() => {
    committed.current = pathname;
    return leavePage;
  }, [pathname]);
  useEffect(() => {
    let last = hashPath();
    const onChange = () => {
      const next = hashPath();
      if (next === last) return;
      last = next;
      if (next === committed.current) return;
      leavePage();
    };
    window.addEventListener('hashchange', onChange);
    return () => window.removeEventListener('hashchange', onChange);
  }, []);
  return null;
}
