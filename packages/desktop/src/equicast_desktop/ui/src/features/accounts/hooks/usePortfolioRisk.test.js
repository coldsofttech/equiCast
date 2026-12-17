import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, configure, renderHook, waitFor } from '@testing-library/react';
import { getAccountRisk, getPieRisk } from '../../../api/accounts/index.js';
import config from '../../../config/config.js';
import { usePortfolioRisk } from './usePortfolioRisk.js';

vi.mock('../../../api/accounts/index.js', () => ({ getAccountRisk: vi.fn(), getPieRisk: vi.fn() }));

// These tests count calls, so they render once; StrictMode's double run of effects is covered
// by the other tests.
beforeAll(() => configure({ reactStrictMode: false }));
afterAll(() => configure({ reactStrictMode: true }));

beforeEach(() => {
  vi.mocked(getAccountRisk).mockReset();
  vi.mocked(getPieRisk).mockReset();
});

describe('usePortfolioRisk', () => {
  it('loads the risk of an account when no pie is given', async () => {
    vi.mocked(getAccountRisk).mockResolvedValue(/** @type {any} */ ({ level: 3 }));
    const { result } = renderHook(() => usePortfolioRisk(4, undefined, 1));
    expect(result.current).toMatchObject({ data: null, failed: false });
    await waitFor(() => expect(result.current.data).toEqual({ level: 3 }));
    expect(getAccountRisk).toHaveBeenCalledWith(4);
    expect(getPieRisk).not.toHaveBeenCalled();
  });

  it('loads the risk of a pie', async () => {
    vi.mocked(getPieRisk).mockResolvedValue(/** @type {any} */ ({ level: 5 }));
    const { result } = renderHook(() => usePortfolioRisk(4, 9, 1));
    await waitFor(() => expect(result.current.data).toEqual({ level: 5 }));
    expect(getPieRisk).toHaveBeenCalledWith(4, 9);
  });

  it('asks again after a failed request, and recovers', async () => {
    vi.mocked(getAccountRisk)
      .mockRejectedValueOnce(new Error('boom'))
      .mockResolvedValue(/** @type {any} */ ({ level: 2 }));
    const { result } = renderHook(() => usePortfolioRisk(4, undefined, 1));
    await waitFor(() => expect(result.current.data).toEqual({ level: 2 }), { timeout: 6000 });
    expect(result.current.failed).toBe(false);
    expect(getAccountRisk).toHaveBeenCalledTimes(2);
  }, 10000);

  it('reports a failure once the tries run out', async () => {
    vi.useFakeTimers();
    try {
      vi.mocked(getAccountRisk).mockRejectedValue(new Error('boom'));
      const { result } = renderHook(() => usePortfolioRisk(4, undefined, 1));
      await act(() => vi.runAllTimersAsync());
      expect(result.current.failed).toBe(true);
      expect(result.current.data).toBeNull();
      expect(getAccountRisk).toHaveBeenCalledTimes(config.polling.pricesMaxRetries);
    } finally {
      vi.useRealTimers();
    }
  });

  it('asks again while the risk is not rated, and stops once it is', async () => {
    vi.mocked(getAccountRisk)
      .mockResolvedValueOnce(/** @type {any} */ ({ level: null }))
      .mockResolvedValue(/** @type {any} */ ({ level: 4 }));
    const { result } = renderHook(() => usePortfolioRisk(4, undefined, 1));
    await waitFor(() => expect(result.current.data).toEqual({ level: 4 }), { timeout: 6000 });
    expect(getAccountRisk).toHaveBeenCalledTimes(2);
  }, 10000);

  it('loads nothing without a refresh key', () => {
    renderHook(() => usePortfolioRisk(4, undefined, null));
    expect(getAccountRisk).not.toHaveBeenCalled();
  });

  it('counts an answer for another pie as still loading', async () => {
    vi.mocked(getPieRisk).mockResolvedValue(/** @type {any} */ ({ level: 5 }));
    vi.mocked(getAccountRisk).mockReturnValue(new Promise(() => {}));
    const { result, rerender } = renderHook(({ pie }) => usePortfolioRisk(4, pie, 1), {
      initialProps: { pie: /** @type {number | undefined} */ (9) },
    });
    await waitFor(() => expect(result.current.data).not.toBeNull());
    rerender({ pie: undefined });
    expect(result.current).toEqual({ data: null, failed: false });
  });
});
