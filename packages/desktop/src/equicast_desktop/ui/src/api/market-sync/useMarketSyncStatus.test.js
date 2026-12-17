import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { getMarketSyncStatus, refreshMarketData, setMarketSyncThreads } from './market-sync.js';
import config from '../../config/config.js';
import { useMarketSyncStatus } from './useMarketSyncStatus.js';

vi.mock('./market-sync.js', () => ({
  getMarketSyncStatus: vi.fn(),
  refreshMarketData: vi.fn(),
  setMarketSyncThreads: vi.fn(),
}));

const POLL_MS = config.polling.marketSyncStatusMs;
const settle = () => act(() => vi.advanceTimersByTimeAsync(0));

beforeEach(() => {
  vi.useFakeTimers();
  vi.mocked(getMarketSyncStatus).mockReset().mockResolvedValue({ state: 'idle' });
  vi.mocked(refreshMarketData).mockReset().mockResolvedValue(undefined);
  vi.mocked(setMarketSyncThreads).mockReset().mockResolvedValue(undefined);
});
afterEach(() => vi.useRealTimers());

describe('useMarketSyncStatus', () => {
  it('loads the status and does not poll while idle', async () => {
    const { result } = renderHook(() => useMarketSyncStatus());
    await settle();
    expect(result.current.status).toEqual({ state: 'idle' });
    const calls = vi.mocked(getMarketSyncStatus).mock.calls.length;
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS * 3));
    expect(getMarketSyncStatus).toHaveBeenCalledTimes(calls);
  });

  it('polls while a run is going', async () => {
    vi.mocked(getMarketSyncStatus).mockResolvedValue({ state: 'running' });
    renderHook(() => useMarketSyncStatus());
    await settle();
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(vi.mocked(getMarketSyncStatus).mock.calls.length).toBeGreaterThan(1);
  });

  it('keeps the error of a failed refresh', async () => {
    vi.mocked(refreshMarketData).mockRejectedValue(new Error('already running'));
    const { result } = renderHook(() => useMarketSyncStatus());
    await settle();
    await act(() => result.current.refresh());
    expect(result.current.error).toBe('already running');
  });

  it('says whether the threads were saved', async () => {
    const { result } = renderHook(() => useMarketSyncStatus());
    await settle();
    let saved;
    await act(async () => {
      saved = await result.current.chooseThreads(2);
    });
    expect(saved).toBe(true);
    vi.mocked(setMarketSyncThreads).mockRejectedValue(new Error('no'));
    await act(async () => {
      saved = await result.current.chooseThreads(99);
    });
    expect(saved).toBe(false);
  });
});
