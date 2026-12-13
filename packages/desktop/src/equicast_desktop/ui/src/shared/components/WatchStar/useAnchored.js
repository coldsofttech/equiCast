// Keeps a floating panel beside the button that opened it.
import { useLayoutEffect } from 'react';

const GAP = 6;
const MARGIN = 8;

/**
 * Places a fixed panel under `anchorRef`, or above it where there is more room, inside the window.
 * It follows scrolling and resizing. Being fixed, it is not clipped by a scrolling table.
 *
 * @param {boolean} open
 * @param {import('react').RefObject<HTMLElement | null>} anchorRef
 * @param {import('react').RefObject<HTMLElement | null>} panelRef
 */
export function useAnchored(open, anchorRef, panelRef) {
  useLayoutEffect(() => {
    if (!open) return undefined;
    const place = () => {
      const anchor = anchorRef.current?.getBoundingClientRect();
      const panel = panelRef.current;
      if (!anchor || !panel) return;
      const { offsetWidth: width, offsetHeight: height } = panel;
      const left = Math.min(anchor.left, window.innerWidth - width - MARGIN);
      const below = anchor.bottom + GAP;
      const above = anchor.top - GAP - height;
      const fits = below + height <= window.innerHeight - MARGIN;
      panel.style.left = `${Math.max(left, MARGIN)}px`;
      panel.style.top = `${fits || above < MARGIN ? below : above}px`;
    };
    place();
    // The panel's height changes as the list is filtered.
    const resized = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(place);
    if (panelRef.current) resized?.observe(panelRef.current);
    window.addEventListener('resize', place);
    window.addEventListener('scroll', place, true);
    return () => {
      resized?.disconnect();
      window.removeEventListener('resize', place);
      window.removeEventListener('scroll', place, true);
    };
  }, [open, anchorRef, panelRef]);
}
