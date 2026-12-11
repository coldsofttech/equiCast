import { StrictMode } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { useScrolledPast } from './useScrolledPast.js';

/** Replace IntersectionObserver with one the test drives. */
function stubObserver() {
  const observer = {
    /** @type {(entries: { isIntersecting: boolean }[]) => void} */
    report: () => {},
    disconnect: vi.fn(),
  };
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      /** @param {(entries: { isIntersecting: boolean }[]) => void} callback */
      constructor(callback) {
        observer.report = callback;
      }
      observe() {}
      disconnect() {
        observer.disconnect();
      }
    },
  );
  return observer;
}

describe('useScrolledPast', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('follows whether the element is in view, and stops watching on unmount', () => {
    const observer = stubObserver();
    const ref = { current: document.createElement('div') };
    const { result, unmount } = renderHook(() => useScrolledPast(ref, true), {
      wrapper: StrictMode,
    });
    expect(result.current).toBe(false);
    act(() => observer.report([{ isIntersecting: false }]));
    expect(result.current).toBe(true);
    act(() => observer.report([{ isIntersecting: true }]));
    expect(result.current).toBe(false);
    unmount();
    expect(observer.disconnect).toHaveBeenCalled();
  });

  it('does nothing without an element', () => {
    stubObserver();
    const ref = { current: null };
    const { result } = renderHook(() => useScrolledPast(ref, false));
    expect(result.current).toBe(false);
  });
});
