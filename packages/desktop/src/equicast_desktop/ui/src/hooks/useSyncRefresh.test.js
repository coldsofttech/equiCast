import { act, renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { getMarketSyncStatus } from '../api/market-sync/index.js';
import config from '../config/config.js';
import { useSyncRefresh } from './useSyncRefresh.js';

vi.mock('../api/market-sync/index.js', () => ({ getMarketSyncStatus: vi.fn() }));

const SYNC = config.polling.syncRefreshMs;
const status = (state) => /** @type {any} */ ({ state });

describe('useSyncRefresh', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.mocked(getMarketSyncStatus).mockReset();
  });
  afterEach(() => vi.useRealTimers());

  it('stays still while no sync is running', async () => {
    vi.mocked(getMarketSyncStatus).mockResolvedValue(status('idle'));
    const { result } = renderHook(() => useSyncRefresh());
    await act(() => vi.advanceTimersByTimeAsync(SYNC * 3));
    expect(result.current).toBe(0);
  });

  it('goes up while a sync runs, and once more when it finishes', async () => {
    vi.mocked(getMarketSyncStatus)
      .mockResolvedValueOnce(status('running'))
      .mockResolvedValueOnce(status('running'))
      .mockResolvedValue(status('idle'));
    const { result } = renderHook(() => useSyncRefresh());
    await act(() => vi.advanceTimersByTimeAsync(SYNC * 4));
    const finished = result.current;
    expect(finished).toBeGreaterThanOrEqual(2);
    await act(() => vi.advanceTimersByTimeAsync(SYNC * 3));
    expect(result.current).toBe(finished);
  });

  it('keeps going when the status cannot be read', async () => {
    vi.mocked(getMarketSyncStatus).mockRejectedValue(new Error('down'));
    const { result } = renderHook(() => useSyncRefresh());
    await act(() => vi.advanceTimersByTimeAsync(SYNC * 2));
    expect(result.current).toBe(0);
  });
});
