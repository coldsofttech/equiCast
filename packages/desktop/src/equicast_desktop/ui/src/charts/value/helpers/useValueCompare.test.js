import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { getBenchmarkHistory } from '../../../api/benchmark/index.js';
import { useBenchmark } from '../../../hooks/useBenchmark.js';
import { useSeries } from './useSeries.js';
import { useValueCompare } from './useValueCompare.js';

vi.mock('../../../api/benchmark/index.js', () => ({ getBenchmarkHistory: vi.fn() }));
vi.mock('../../../hooks/useBenchmark.js', () => ({ useBenchmark: vi.fn() }));
vi.mock('./useSeries.js', () => ({ useSeries: vi.fn(() => ({ bars: [] })) }));

const pie = { id: 'pie:4', label: 'Tech' };
const index = { id: 'index:^GSPC', label: 'S&P 500' };

/** The fetcher the hook last gave `useSeries`. */
const fetcher = () => vi.mocked(useSeries).mock.lastCall?.[0];

beforeEach(() => {
  vi.mocked(useBenchmark).mockReturnValue(true);
  vi.mocked(useSeries).mockClear();
  vi.mocked(getBenchmarkHistory).mockReset();
});

describe('useValueCompare', () => {
  it('has nothing to fetch until something is picked', () => {
    const { result } = renderHook(() => useValueCompare(vi.fn()));
    expect(result.current.compare).toBeNull();
    expect(fetcher()).toBeNull();
  });

  it('loads another of its kind through the loader', async () => {
    const load = vi.fn().mockResolvedValue('bars');
    const { result } = renderHook(() => useValueCompare(load));
    act(() => result.current.setCompare(pie));
    await expect(fetcher()?.()).resolves.toBe('bars');
    expect(load).toHaveBeenCalledWith('pie:4');
  });

  it('loads an index through the benchmark history', async () => {
    vi.mocked(getBenchmarkHistory).mockResolvedValue('index bars');
    const { result } = renderHook(() => useValueCompare(vi.fn()));
    act(() => result.current.setCompare(index));
    await expect(fetcher()?.()).resolves.toBe('index bars');
    expect(getBenchmarkHistory).toHaveBeenCalledWith('^GSPC');
  });

  it('drops an index when the license does not cover it', () => {
    vi.mocked(useBenchmark).mockReturnValue(false);
    const { result } = renderHook(() => useValueCompare(vi.fn()));
    act(() => result.current.setCompare(index));
    expect(result.current.compare).toBeNull();
    expect(fetcher()).toBeNull();
  });

  it('keeps another of its kind without a license', () => {
    vi.mocked(useBenchmark).mockReturnValue(false);
    const { result } = renderHook(() => useValueCompare(vi.fn()));
    act(() => result.current.setCompare(pie));
    expect(result.current.compare).toEqual(pie);
  });

  it('has nothing to fetch without a loader', () => {
    const { result } = renderHook(() => useValueCompare(undefined));
    act(() => result.current.setCompare(pie));
    expect(fetcher()).toBeNull();
  });
});
