import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useSearchHold } from './useSearchHold.js';
import { holdMarketSyncForSearch } from '../api/market-sync';

vi.mock('../api/market-sync', () => ({
  holdMarketSyncForSearch: vi.fn(() => Promise.resolve()),
}));

describe('useSearchHold', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.mocked(holdMarketSyncForSearch).mockClear();
  });
  afterEach(() => vi.useRealTimers());

  it('does nothing while no search is open', () => {
    renderHook(() => useSearchHold(false));
    vi.advanceTimersByTime(20000);
    expect(holdMarketSyncForSearch).not.toHaveBeenCalled();
  });

  it('tells the sync at once and again while the search stays open', () => {
    const { unmount } = renderHook(() => useSearchHold(true));
    // StrictMode runs the effect twice on mount, so count from what mounting did.
    const mounted = vi.mocked(holdMarketSyncForSearch).mock.calls.length;
    expect(mounted).toBeGreaterThanOrEqual(1);
    vi.advanceTimersByTime(10000);
    expect(holdMarketSyncForSearch).toHaveBeenCalledTimes(mounted + 2);
    unmount();
    vi.advanceTimersByTime(10000);
    expect(holdMarketSyncForSearch).toHaveBeenCalledTimes(mounted + 2);
  });

  it('ignores a failed call', () => {
    vi.mocked(holdMarketSyncForSearch).mockRejectedValueOnce(new Error('down'));
    expect(() => renderHook(() => useSearchHold(true))).not.toThrow();
  });
});
