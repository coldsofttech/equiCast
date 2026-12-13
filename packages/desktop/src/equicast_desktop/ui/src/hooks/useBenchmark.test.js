import { renderHook, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { getBenchmarkStatus } from '../api/benchmark/index.js';
import { useBenchmark } from './useBenchmark.js';

vi.mock('../api/benchmark/index.js', () => ({ getBenchmarkStatus: vi.fn() }));

afterEach(() => vi.resetAllMocks());

describe('useBenchmark', () => {
  it('is true once index comparison is unlocked', async () => {
    vi.mocked(getBenchmarkStatus).mockResolvedValue({ available: true });
    const { result } = renderHook(() => useBenchmark());
    await waitFor(() => expect(result.current).toBe(true));
  });

  it('stays false when the answer cannot be had', async () => {
    vi.mocked(getBenchmarkStatus).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useBenchmark());
    await waitFor(() => expect(getBenchmarkStatus).toHaveBeenCalled());
    expect(result.current).toBe(false);
  });
});
