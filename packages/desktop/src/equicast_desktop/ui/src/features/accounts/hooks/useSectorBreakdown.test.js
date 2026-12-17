import { describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { useSectorBreakdown } from './useSectorBreakdown.js';

describe('useSectorBreakdown', () => {
  it('is empty while loading, then holds the data', async () => {
    const load = vi.fn().mockResolvedValue({ total: 10, sectors: [] });
    const { result } = renderHook(() => useSectorBreakdown(load));
    expect(result.current).toEqual({ data: null, failed: false });
    await waitFor(() => expect(result.current.data).toEqual({ total: 10, sectors: [] }));
    expect(result.current.failed).toBe(false);
  });

  it('reports a failure', async () => {
    const load = vi.fn().mockRejectedValue(new Error('boom'));
    const { result } = renderHook(() => useSectorBreakdown(load));
    await waitFor(() => expect(result.current.failed).toBe(true));
    expect(result.current.data).toBeNull();
  });

  it('counts the answer of an earlier loader as still loading', async () => {
    const first = vi.fn().mockResolvedValue({ total: 1, sectors: [] });
    const second = vi.fn().mockReturnValue(new Promise(() => {}));
    const { result, rerender } = renderHook(({ load }) => useSectorBreakdown(load), {
      initialProps: { load: first },
    });
    await waitFor(() => expect(result.current.data).not.toBeNull());
    rerender({ load: second });
    expect(result.current).toEqual({ data: null, failed: false });
  });
});
