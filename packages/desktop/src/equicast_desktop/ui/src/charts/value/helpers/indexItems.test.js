import { describe, expect, it } from 'vitest';
import { indexSymbol, toIndexItems } from './indexItems.js';

describe('toIndexItems', () => {
  it('keeps only the indexes, however the type is spelled', () => {
    const items = toIndexItems([
      { symbol: '^GSPC', name: 'S&P 500', instrument_type: 'INDEX' },
      { symbol: 'MSFT', name: 'Microsoft', instrument_type: 'Equity' },
      { symbol: '^FTSE', instrument_type: ' Index ' },
      { symbol: 'X', instrument_type: null },
    ]);
    expect(items).toEqual([
      { id: 'index:^GSPC', label: 'S&P 500', group: 'Index' },
      { id: 'index:^FTSE', label: '^FTSE', group: 'Index' },
    ]);
  });

  it('returns nothing for no instruments', () => {
    expect(toIndexItems([])).toEqual([]);
  });
});

describe('indexSymbol', () => {
  it('reads the ticker of an index id', () => {
    expect(indexSymbol('index:^GSPC')).toBe('^GSPC');
  });

  it('is null for any other id', () => {
    expect(indexSymbol('pie:4')).toBeNull();
  });
});
