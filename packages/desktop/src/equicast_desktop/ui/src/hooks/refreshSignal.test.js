import { act, renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import config from '../config/config.js';
import { useMinuteRefresh } from './refreshSignal.js';

const pending = vi.hoisted(() => ({ count: 0 }));
vi.mock('../api/core/api.js', () => ({ pendingRequests: () => pending.count }));

const MINUTE = config.polling.accountRefreshMs;
const IDLE = config.polling.accountRefreshIdleMs;

/** @param {'visible' | 'hidden'} state */
function setVisibility(state) {
  Object.defineProperty(document, 'visibilityState', { configurable: true, value: state });
  document.dispatchEvent(new Event('visibilitychange'));
}

describe('useMinuteRefresh', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    pending.count = 0;
    setVisibility('visible');
  });
  afterEach(() => vi.useRealTimers());

  it('goes up once a minute', () => {
    const { result } = renderHook(() => useMinuteRefresh());
    expect(result.current).toBe(0);
    act(() => vi.advanceTimersByTime(MINUTE));
    expect(result.current).toBe(1);
    act(() => vi.advanceTimersByTime(MINUTE));
    expect(result.current).toBe(2);
  });

  it('waits for calls on their way instead of piling up behind them', () => {
    const { result } = renderHook(() => useMinuteRefresh());
    pending.count = 1;
    act(() => vi.advanceTimersByTime(MINUTE));
    expect(result.current).toBe(0);
    pending.count = 0;
    act(() => vi.advanceTimersByTime(IDLE));
    expect(result.current).toBe(1);
  });

  it('pauses while hidden and refreshes once when shown again', () => {
    const { result } = renderHook(() => useMinuteRefresh());
    act(() => setVisibility('hidden'));
    act(() => vi.advanceTimersByTime(MINUTE * 3));
    expect(result.current).toBe(0);
    act(() => setVisibility('visible'));
    expect(result.current).toBe(1);
  });
});
