import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { getAccountRisk, getPieRisk } from '../../../api/accounts/index.js';
import { usePortfolioRisk } from './usePortfolioRisk.js';

vi.mock('../../../api/accounts/index.js', () => ({ getAccountRisk: vi.fn(), getPieRisk: vi.fn() }));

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

  it('reports a failure', async () => {
    vi.mocked(getAccountRisk).mockRejectedValue(new Error('boom'));
    const { result } = renderHook(() => usePortfolioRisk(4, undefined, 1));
    await waitFor(() => expect(result.current.failed).toBe(true));
    expect(result.current.data).toBeNull();
  });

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
