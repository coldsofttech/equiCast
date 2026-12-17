import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook, waitFor } from '@testing-library/react';
import { getAccountSummary } from '../../../api/accounts/index.js';
import { useAccountSummary } from './useAccountSummary.js';

vi.mock('../../../api/accounts/index.js', () => ({ getAccountSummary: vi.fn() }));

beforeEach(() => {
  vi.mocked(getAccountSummary).mockReset();
});

describe('useAccountSummary', () => {
  it('is null until the first answer, then holds it with its time', async () => {
    vi.mocked(getAccountSummary).mockResolvedValue({ realised: 1, today_change: 2, today_pct: 3 });
    const { result } = renderHook(() => useAccountSummary(4, 0));
    expect(result.current).toBeNull();
    await waitFor(() => expect(result.current).not.toBeNull());
    expect(result.current).toMatchObject({ realised: 1, today_change: 2, today_pct: 3 });
    expect(result.current?.updated).toBeInstanceOf(Date);
    expect(getAccountSummary).toHaveBeenCalledWith(4);
  });

  it('asks again when the tick goes up', async () => {
    vi.mocked(getAccountSummary).mockResolvedValue({ realised: 1, today_change: 0, today_pct: 0 });
    const { result, rerender } = renderHook(({ tick }) => useAccountSummary(4, tick), {
      initialProps: { tick: 0 },
    });
    await waitFor(() => expect(result.current).not.toBeNull());
    rerender({ tick: 1 });
    await waitFor(() => expect(getAccountSummary).toHaveBeenCalledTimes(2));
  });

  it('keeps the last answer when a refresh fails', async () => {
    vi.mocked(getAccountSummary).mockResolvedValueOnce({
      realised: 1,
      today_change: 0,
      today_pct: 0,
    });
    const { result, rerender } = renderHook(({ tick }) => useAccountSummary(4, tick), {
      initialProps: { tick: 0 },
    });
    await waitFor(() => expect(result.current).not.toBeNull());
    // Let the first request finish, so the refresh below is not held back by it.
    await act(async () => {});
    vi.mocked(getAccountSummary).mockRejectedValue(new Error('offline'));
    rerender({ tick: 1 });
    await waitFor(() => expect(getAccountSummary).toHaveBeenCalledTimes(2));
    expect(result.current?.realised).toBe(1);
  });
});
