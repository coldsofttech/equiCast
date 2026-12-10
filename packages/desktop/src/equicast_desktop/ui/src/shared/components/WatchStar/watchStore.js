// What the stars show, held once so that every star on screen agrees without a reload.
import { getWatchlistMemberships, listWatchlists } from '../../../api/watchlists/index.js';

/**
 * @typedef {{ id: number, name: string, is_default: boolean, icon?: string | null,
 *   item_count: number }} List
 * @typedef {{ lists: List[], memberships: Record<string, number[]> } | null} Watched
 */

let state = /** @type {Watched} */ (null);
// Counts requests, so that a slow, older answer cannot replace a newer one.
let latest = 0;
const listeners = /** @type {Set<() => void>} */ (new Set());

/** Reads the lists and what they hold again, and tells every star. */
export async function refreshWatched() {
  const turn = ++latest;
  const [lists, memberships] = await Promise.all([listWatchlists(), getWatchlistMemberships()]);
  if (turn !== latest) return;
  state = { lists, memberships };
  listeners.forEach((listener) => listener());
}

/**
 * Reads again when the first star appears, so that changes made elsewhere, or by another user
 * signed in since, are not shown stale.
 * @param {() => void} listener
 */
export function subscribeWatched(listener) {
  if (listeners.size === 0) {
    state = null;
    // The stars stay disabled if this fails.
    refreshWatched().catch(() => {});
  }
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export const watched = () => state;
