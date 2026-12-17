import { act, renderHook } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { usePager } from './usePager.js';

const rows = Array.from({ length: 7 }, (_, i) => i);

describe('usePager', () => {
  it('shows the first page and counts the pages', () => {
    const { result } = renderHook(() => usePager(rows, 3));
    expect(result.current.shown).toEqual([0, 1, 2]);
    expect(result.current.pages).toBe(3);
  });

  it('moves to another page', () => {
    const { result } = renderHook(() => usePager(rows, 3));
    act(() => result.current.setPage(2));
    expect(result.current.shown).toEqual([6]);
  });

  it('goes back to the first page when the reset key changes', () => {
    const { result, rerender } = renderHook(({ key }) => usePager(rows, 3, key), {
      initialProps: { key: 'a' },
    });
    act(() => result.current.setPage(2));
    rerender({ key: 'b' });
    expect(result.current.page).toBe(0);
  });

  it('stays on the last page when the list gets shorter', () => {
    const { result, rerender } = renderHook(({ list }) => usePager(list, 3), {
      initialProps: { list: rows },
    });
    act(() => result.current.setPage(2));
    rerender({ list: rows.slice(0, 4) });
    expect(result.current.page).toBe(1);
    expect(result.current.shown).toEqual([3]);
  });

  it('has one empty page for an empty list', () => {
    const { result } = renderHook(() => usePager([], 3));
    expect(result.current.pages).toBe(1);
    expect(result.current.shown).toEqual([]);
  });
});
