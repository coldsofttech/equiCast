import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { getAccountToday } from '../../../api/accounts/index.js';
import { useAccountToday } from './useAccountToday.js';

vi.mock('../../../api/accounts/index.js', () => ({ getAccountToday: vi.fn() }));

beforeEach(() => {
  vi.mocked(getAccountToday).mockReset();
});

describe('useAccountToday', () => {
  it('is null until the first answer, then holds it with its time', async () => {
    vi.mocked(getAccountToday).mockResolvedValue({ change: 2, pct: 3 });
    const { result } = renderHook(() => useAccountToday(4, 0));
    expect(result.current).toBeNull();
    await waitFor(() => expect(result.current).not.toBeNull());
    expect(result.current).toMatchObject({ today_change: 2, today_pct: 3 });
    expect(result.current?.updated).toBeInstanceOf(Date);
    expect(getAccountToday).toHaveBeenCalledWith(4);
  });

  it('asks again when the tick goes up', async () => {
    vi.mocked(getAccountToday).mockResolvedValue({ change: 0, pct: 0 });
    const { result, rerender } = renderHook(({ tick }) => useAccountToday(4, tick), {
      initialProps: { tick: 0 },
    });
    await waitFor(() => expect(result.current).not.toBeNull());
    rerender({ tick: 1 });
    await waitFor(() => expect(getAccountToday).toHaveBeenCalledTimes(2));
  });
});
