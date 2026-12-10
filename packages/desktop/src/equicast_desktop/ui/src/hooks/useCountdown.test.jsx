import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { useCountdown } from './useCountdown.js';

describe('useCountdown', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('ticks down once a second and stops at zero', () => {
    const { result } = renderHook(() => useCountdown(3));
    expect(result.current).toBe(3);
    act(() => vi.advanceTimersByTime(1000));
    expect(result.current).toBe(2);
    act(() => vi.advanceTimersByTime(5000));
    expect(result.current).toBe(0);
  });

  it('restarts when the seconds change', () => {
    const { result, rerender } = renderHook(({ s }) => useCountdown(s), {
      initialProps: { s: 5 },
    });
    act(() => vi.advanceTimersByTime(2000));
    rerender({ s: 10 });
    expect(result.current).toBe(10);
  });

  it('stays at zero without a pause', () => {
    const { result } = renderHook(() => useCountdown(0));
    act(() => vi.advanceTimersByTime(3000));
    expect(result.current).toBe(0);
  });
});
