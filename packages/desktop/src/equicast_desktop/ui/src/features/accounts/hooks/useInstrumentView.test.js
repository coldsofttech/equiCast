import { act, renderHook } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { useInstrumentView } from './useInstrumentView.js';

const ITEMS = [
  { source_ticker: 'B', match: 'saved' },
  { source_ticker: 'A', match: 'none' },
  { source_ticker: 'C', match: 'saved' },
];

describe('useInstrumentView', () => {
  it('keeps file order until a column is sorted', () => {
    const { result } = renderHook(() => useInstrumentView(ITEMS));
    expect(result.current.view.map((i) => i.source_ticker)).toEqual(['B', 'A', 'C']);
  });

  it('cycles ascending, descending, then back to file order', () => {
    const { result } = renderHook(() => useInstrumentView(ITEMS));
    act(() => result.current.sortBy('ticker'));
    expect(result.current.view.map((i) => i.source_ticker)).toEqual(['A', 'B', 'C']);
    act(() => result.current.sortBy('ticker'));
    expect(result.current.view.map((i) => i.source_ticker)).toEqual(['C', 'B', 'A']);
    act(() => result.current.sortBy('ticker'));
    expect(result.current.view.map((i) => i.source_ticker)).toEqual(['B', 'A', 'C']);
  });

  it('filters by match and sorts by match label', () => {
    const { result } = renderHook(() => useInstrumentView(ITEMS));
    act(() => result.current.setMatch('saved'));
    expect(result.current.view).toHaveLength(2);
    act(() => result.current.setMatch(''));
    act(() => result.current.sortBy('match'));
    expect(result.current.view[0].match).toBe('none');
  });
});
