import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { getPieSummary } from '../../../api/accounts/index.js';
import { usePieSummary } from './usePieSummary.js';

vi.mock('../../../api/accounts/index.js', () => ({
  getPieSummary: vi.fn(),
  getPieToday: vi.fn(() => new Promise(() => undefined)),
}));

beforeEach(() => {
  vi.mocked(getPieSummary).mockReset();
});

describe('usePieSummary', () => {
  it('is null until the answer arrives, then holds it with its time', async () => {
    vi.mocked(getPieSummary).mockResolvedValue({ realised: 5, today_change: 1, today_pct: 2 });
    const { result } = renderHook(() => usePieSummary(4, 9, 0));
    expect(result.current).toBeNull();
    await waitFor(() => expect(result.current?.realised).toBe(5));
    expect(result.current?.updated).toBeInstanceOf(Date);
    expect(getPieSummary).toHaveBeenCalledWith(4, 9);
  });

  it('asks again when the tick goes up', async () => {
    vi.mocked(getPieSummary).mockResolvedValue({ realised: 5, today_change: 1, today_pct: 2 });
    const { rerender } = renderHook(({ tick }) => usePieSummary(4, 9, tick), {
      initialProps: { tick: 0 },
    });
    await waitFor(() => expect(getPieSummary).toHaveBeenCalled());
    const before = vi.mocked(getPieSummary).mock.calls.length;
    rerender({ tick: 1 });
    await waitFor(() => expect(getPieSummary).toHaveBeenCalledTimes(before + 1));
  });

  it('stays null when the call fails', async () => {
    vi.mocked(getPieSummary).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => usePieSummary(4, 9, 0));
    await waitFor(() => expect(getPieSummary).toHaveBeenCalled());
    expect(result.current).toBeNull();
  });
});
