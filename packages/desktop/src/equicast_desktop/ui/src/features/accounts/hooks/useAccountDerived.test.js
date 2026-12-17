import { renderHook } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { useAccountDerived, useInstrumentLabels } from './useAccountDerived.js';

const sorts = {
  holdings: { key: 'alphabetical', descending: false },
  pies: { key: 'alphabetical', descending: false },
};
const held = (ticker, value = 1) => ({
  ticker,
  name: `${ticker} Inc`,
  icon_url: '',
  quantity: 1,
  value,
  profit: 0,
  profit_pct: 0,
});

describe('useAccountDerived', () => {
  it('looks up only the pie symbols that are not also held directly', () => {
    const holdings = [held('AAPL')];
    const combined = [
      { symbol: 'AAPL', quantity: 1 },
      { symbol: 'MSFT', quantity: 1 },
    ];
    const { result } = renderHook(() => useAccountDerived(combined, holdings, [], sorts));
    expect(result.current.lookups).toEqual(['MSFT']);
  });

  it('sorts holdings and pies by the chosen order', () => {
    const holdings = [held('B'), held('A')];
    const pies = [
      { id: 1, name: 'Zed' },
      { id: 2, name: 'Alpha' },
    ];
    const { result } = renderHook(() => useAccountDerived([], holdings, pies, sorts));
    expect(result.current.sortedHoldings.map((h) => h.ticker)).toEqual(['A', 'B']);
    expect(result.current.sortedPies.map((p) => p.name)).toEqual(['Alpha', 'Zed']);
  });

  it('keeps its results while nothing it depends on changes', () => {
    const holdings = [held('A')];
    const combined = [{ symbol: 'A', quantity: 1 }];
    const pies = [];
    const { result, rerender } = renderHook(() =>
      useAccountDerived(combined, holdings, pies, sorts),
    );
    const first = result.current;
    rerender();
    expect(result.current.stats).toBe(first.stats);
    expect(result.current.sortedHoldings).toBe(first.sortedHoldings);
    expect(result.current.lookups).toBe(first.lookups);
  });
});

describe('useInstrumentLabels', () => {
  it('prefers what a direct holding carries over a looked-up name', () => {
    const details = {
      aapl: { name: 'Looked up', icon: 'a.png' },
      msft: { name: 'Microsoft', icon: 'm.png' },
    };
    const { result } = renderHook(() => useInstrumentLabels(details, [held('AAPL')]));
    expect(result.current.AAPL).toEqual({ name: 'AAPL Inc', icon_url: '' });
    expect(result.current.MSFT).toEqual({ name: 'Microsoft', icon_url: 'm.png' });
  });
});
