import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { getPieToday } from '../../../api/accounts/index.js';
import { usePieToday } from './usePieToday.js';

vi.mock('../../../api/accounts/index.js', () => ({ getPieToday: vi.fn() }));

beforeEach(() => {
  vi.mocked(getPieToday).mockReset();
});

describe('usePieToday', () => {
  it('is null until the first answer, then holds it with its time', async () => {
    vi.mocked(getPieToday).mockResolvedValue({ change: 2, pct: 3 });
    const { result } = renderHook(() => usePieToday(4, 9, 0));
    expect(result.current).toBeNull();
    await waitFor(() => expect(result.current).not.toBeNull());
    expect(result.current).toMatchObject({ today_change: 2, today_pct: 3 });
    expect(result.current?.updated).toBeInstanceOf(Date);
    expect(getPieToday).toHaveBeenCalledWith(4, 9);
  });

  it('asks again when the tick goes up', async () => {
    vi.mocked(getPieToday).mockResolvedValue({ change: 0, pct: 0 });
    const { result, rerender } = renderHook(({ tick }) => usePieToday(4, 9, tick), {
      initialProps: { tick: 0 },
    });
    await waitFor(() => expect(result.current).not.toBeNull());
    // StrictMode asks twice on mount, so count from what mounting did.
    await waitFor(() => expect(getPieToday).toHaveBeenCalledTimes(2));
    rerender({ tick: 1 });
    await waitFor(() => expect(getPieToday).toHaveBeenCalledTimes(3));
  });
});
