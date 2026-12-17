import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { leavePage } from '../../../api/core/index.js';

/**
 * Cancels the loads of the page being left. A cleanup runs before the next page's effects start
 * their own requests, so only the old page's calls are stopped. Renders nothing.
 */
export function CancelOnLeave() {
  const { pathname } = useLocation();
  useEffect(() => leavePage, [pathname]);
  return null;
}
