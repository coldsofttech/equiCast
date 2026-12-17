import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { listPieHoldings } from '../../../api/accounts/index.js';
import { usePieLoad } from './usePieLoad.js';

vi.mock('../../../api/accounts/index.js', () => ({ listPieHoldings: vi.fn() }));

const priced = { symbol: 'AAPL', quantity: 2, price: 5 };

beforeEach(() => {
  vi.mocked(listPieHoldings).mockReset();
});

describe('usePieLoad', () => {
  it('loads the holdings and marks the pie loaded', async () => {
    vi.mocked(listPieHoldings).mockResolvedValue([priced]);
    const { result } = renderHook(() => usePieLoad(4, 9, 0, 5));
    expect(result.current.loaded).toBe(false);
    await waitFor(() => expect(result.current.loaded).toBe(true));
    expect(result.current.holdings).toEqual([priced]);
    expect(listPieHoldings).toHaveBeenCalledWith(4, 9);
  });

  it('reports the error when the first load fails', async () => {
    vi.mocked(listPieHoldings).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => usePieLoad(4, 9, 0, 5));
    await waitFor(() => expect(result.current.loadError).toBe('offline'));
    expect(result.current.loaded).toBe(false);
  });

  it('loads again when the version goes up', async () => {
    vi.mocked(listPieHoldings).mockResolvedValue([priced]);
    const { result, rerender } = renderHook(({ version }) => usePieLoad(4, 9, version, 5), {
      initialProps: { version: 0 },
    });
    await waitFor(() => expect(result.current.loaded).toBe(true));
    const first = vi.mocked(listPieHoldings).mock.calls.length;
    rerender({ version: 1 });
    await waitFor(() =>
      expect(vi.mocked(listPieHoldings).mock.calls.length).toBeGreaterThan(first),
    );
  });
});
