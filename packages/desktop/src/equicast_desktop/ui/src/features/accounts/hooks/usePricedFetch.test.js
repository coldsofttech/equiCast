import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { usePricedFetch } from './usePricedFetch.js';

beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());

const flush = () => act(() => vi.advanceTimersByTimeAsync(3000));

describe('usePricedFetch', () => {
  it('holds the answer and stops asking once every price is known', async () => {
    const load = vi.fn().mockResolvedValue({ unpriced_count: 0, value: 1 });
    const { result } = renderHook(() => usePricedFetch(4, load), { reactStrictMode: false });
    await flush();
    expect(result.current.data).toEqual({ unpriced_count: 0, value: 1 });
    expect(load).toHaveBeenCalledTimes(1);
  });

  it('asks again while a price is unknown, then stops when it arrives', async () => {
    const load = vi
      .fn()
      .mockResolvedValueOnce({ unpriced_count: 2 })
      .mockResolvedValueOnce({ unpriced_count: 0 });
    const { result } = renderHook(() => usePricedFetch(4, load), { reactStrictMode: false });
    await flush();
    await flush();
    await flush();
    expect(load).toHaveBeenCalledTimes(2);
    expect(result.current.data).toEqual({ unpriced_count: 0 });
    expect(result.current.gaveUp).toBe(false);
  });

  it('gives up after the allowed number of answers that still lack a price', async () => {
    const load = vi.fn().mockResolvedValue({ unpriced_count: 1 });
    const { result } = renderHook(() => usePricedFetch(4, load), { reactStrictMode: false });
    for (let i = 0; i < 15; i += 1) await flush();
    expect(result.current.gaveUp).toBe(true);
    expect(load).toHaveBeenCalledTimes(10);
  });

  it('reports the error of a first load that fails', async () => {
    const load = vi.fn().mockImplementation(() => Promise.reject(new Error('down')));
    const { result } = renderHook(() => usePricedFetch(4, load), { reactStrictMode: false });
    await flush();
    expect(result.current.error).toBe('down');
  });
});
