import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { useMediaQuery } from './useMediaQuery.js';

/** @param {boolean} matches */
function mockMedia(matches) {
  /** @type {Set<() => void>} */
  const listeners = new Set();
  const list = {
    matches,
    addEventListener: (/** @type {string} */ _event, /** @type {() => void} */ fn) =>
      listeners.add(fn),
    removeEventListener: (/** @type {string} */ _event, /** @type {() => void} */ fn) =>
      listeners.delete(fn),
  };
  window.matchMedia = /** @type {any} */ (vi.fn(() => list));
  return (/** @type {boolean} */ next) => {
    list.matches = next;
    listeners.forEach((fn) => fn());
  };
}

describe('useMediaQuery', () => {
  const original = window.matchMedia;
  afterEach(() => {
    window.matchMedia = original;
  });

  it('returns the current match and follows changes', () => {
    const change = mockMedia(false);
    const { result } = renderHook(() => useMediaQuery('(min-width: 1100px)'));
    expect(result.current).toBe(false);
    act(() => change(true));
    expect(result.current).toBe(true);
  });

  it('stops listening on unmount', () => {
    const change = mockMedia(false);
    const { result, unmount } = renderHook(() => useMediaQuery('(min-width: 1100px)'));
    unmount();
    act(() => change(true));
    expect(result.current).toBe(false);
  });

  it('is false where matchMedia is missing', () => {
    window.matchMedia = /** @type {any} */ (undefined);
    const { result } = renderHook(() => useMediaQuery('(min-width: 1100px)'));
    expect(result.current).toBe(false);
  });
});
