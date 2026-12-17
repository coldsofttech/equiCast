import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { getBenchmarkHistory } from '../../../api/benchmark/index.js';
import { useBenchmark } from '../../../hooks/useBenchmark.js';
import { useCompare } from './useCompare.js';
import { useHistory } from './usePriceData.js';

vi.mock('../../../api/benchmark/index.js', () => ({ getBenchmarkHistory: vi.fn() }));
vi.mock('../../../hooks/useBenchmark.js', () => ({ useBenchmark: vi.fn() }));
vi.mock('./compareTypes.js', () => ({
  needsBenchmark: vi.fn((_subject, candidate) => candidate === 'Index'),
}));
vi.mock('./usePriceData.js', () => ({
  useHistory: vi.fn(() => ({ bars: [{ t: 1 }], error: '' })),
}));

const stock = { symbol: 'MSFT', instrument_type: 'Equity' };
const index = { symbol: '^GSPC', instrument_type: 'Index' };

beforeEach(() => {
  vi.mocked(useBenchmark).mockReturnValue(true);
  vi.mocked(useHistory).mockClear();
});

describe('useCompare', () => {
  it('starts with nothing to compare and no history requested', () => {
    const { result } = renderHook(() => useCompare('AAPL', 'Equity'));
    expect(result.current.compare).toBeNull();
    expect(useHistory).toHaveBeenLastCalledWith('', undefined);
  });

  it('loads a picked instrument through the default history', () => {
    const { result } = renderHook(() => useCompare('AAPL', 'Equity'));
    act(() => result.current.setCompare(stock));
    expect(result.current.compare).toEqual(stock);
    expect(result.current.compareBars).toEqual([{ t: 1 }]);
    expect(useHistory).toHaveBeenLastCalledWith('MSFT', undefined);
  });

  it('loads an index through the benchmark history when licensed', () => {
    const { result } = renderHook(() => useCompare('AAPL', 'Equity'));
    act(() => result.current.setCompare(index));
    expect(result.current.compare).toEqual(index);
    expect(useHistory).toHaveBeenLastCalledWith('^GSPC', getBenchmarkHistory);
  });

  it('drops an index when the license does not cover it', () => {
    vi.mocked(useBenchmark).mockReturnValue(false);
    const { result } = renderHook(() => useCompare('AAPL', 'Equity'));
    act(() => result.current.setCompare(index));
    expect(result.current.compare).toBeNull();
  });

  it('clears the pick when the instrument changes', () => {
    const { result, rerender } = renderHook(({ symbol }) => useCompare(symbol, 'Equity'), {
      initialProps: { symbol: 'AAPL' },
    });
    act(() => result.current.setCompare(stock));
    rerender({ symbol: 'NVDA' });
    expect(result.current.compare).toBeNull();
  });
});
