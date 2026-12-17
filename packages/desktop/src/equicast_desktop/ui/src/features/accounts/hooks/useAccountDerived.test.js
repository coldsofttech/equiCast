import { renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { getHoldingIcons } from '../../../api/accounts/index.js';
import { useAccountDerived, useInstrumentLabels } from './useAccountDerived.js';

vi.mock('../../../api/accounts/index.js', () => ({ getHoldingIcons: vi.fn() }));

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
  beforeEach(() => {
    vi.mocked(getHoldingIcons).mockResolvedValue({ icons: {} });
  });

  it('prefers what a direct holding carries over a looked-up name', () => {
    const details = {
      aapl: { name: 'Looked up', icon: 'a.png' },
      msft: { name: 'Microsoft', icon: 'm.png' },
    };
    const { result } = renderHook(() => useInstrumentLabels(details, [held('AAPL')], 1));
    expect(result.current.AAPL).toEqual({ name: 'AAPL Inc', icon_url: '' });
    expect(result.current.MSFT).toEqual({ name: 'Microsoft', icon_url: 'm.png' });
  });

  it('gives a holding with no icon of its own the one stored in the market data', async () => {
    vi.mocked(getHoldingIcons).mockResolvedValue({
      icons: { AAPL: '/icon?website=apple', XYZ: null },
    });
    const { result } = renderHook(() => useInstrumentLabels({}, [held('AAPL'), held('XYZ')], 1));
    await waitFor(() => expect(result.current.AAPL.icon_url).toBe('/icon?website=apple'));
    expect(result.current.XYZ.icon_url).toBe('');
  });

  it('keeps the icon a holding carries over the stored one', async () => {
    vi.mocked(getHoldingIcons).mockResolvedValue({ icons: { AAPL: '/icon?website=stored' } });
    const own = { ...held('AAPL'), icon_url: '/icon?website=own' };
    const { result } = renderHook(() => useInstrumentLabels({}, [own], 1));
    await waitFor(() => expect(getHoldingIcons).toHaveBeenCalled());
    expect(result.current.AAPL.icon_url).toBe('/icon?website=own');
  });
});
