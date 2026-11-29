import { describe, expect, it } from 'vitest';
import {
  EMPTY_FILTERS,
  PRESETS,
  TYPES,
  activeChips,
  defaultSort,
  exchangeLabel,
  formatPrice,
  formatSize,
  toParams,
} from './screenerFilters.js';

const SORT = { key: 'market_cap', ascending: false };

describe('toParams', () => {
  it('sends only the filters that are set', () => {
    const params = toParams({ ...EMPTY_FILTERS, region: 'us', peMax: '15' }, SORT, 2);
    expect(params.get('type')).toBe('EQUITY');
    expect(params.get('region')).toBe('us');
    expect(params.get('pe_max')).toBe('15');
    expect(params.has('q')).toBe(false);
    expect(params.get('offset')).toBe('50');
    expect(params.get('sort')).toBe('market_cap');
  });

  it('leaves out the stock-only filters for an ETF', () => {
    const params = toParams(
      { ...EMPTY_FILTERS, type: 'ETF', peMax: '10', yieldMin: '2', region: 'gb' },
      SORT,
      0,
    );
    expect(params.get('type')).toBe('ETF');
    expect(params.get('region')).toBe('gb');
    expect(params.has('pe_max')).toBe(false);
    expect(params.has('dividend_yield_min')).toBe(false);
  });

  it('leaves out region and size for a type that has neither', () => {
    const params = toParams(
      { ...EMPTY_FILTERS, type: 'CURRENCY', region: 'us', marketCapMin: '50000000', priceMin: '1' },
      { key: 'symbol', ascending: true },
      0,
    );
    expect(params.has('region')).toBe(false);
    expect(params.has('market_cap_min')).toBe(false);
    expect(params.get('price_min')).toBe('1');
  });
});

describe('exchange filter', () => {
  it('is sent for stocks, ETFs and funds, but not for a type without exchanges', () => {
    const etf = toParams({ ...EMPTY_FILTERS, type: 'ETF', exchange: 'LSE' }, SORT, 0);
    const index = toParams({ ...EMPTY_FILTERS, type: 'INDEX', exchange: 'LSE' }, SORT, 0);
    expect(etf.get('exchange')).toBe('LSE');
    expect(index.has('exchange')).toBe(false);
  });

  it('is named where the exchange is known, and shows the code where it is not', () => {
    expect(exchangeLabel('LSE')).toBe('London (LSE)');
    expect(exchangeLabel('ZZZ')).toBe('ZZZ');
    expect(activeChips({ ...EMPTY_FILTERS, exchange: 'NMS' })[0].label).toBe(
      'Nasdaq Global Select (NMS)',
    );
  });
});

describe('activeChips', () => {
  it('describes each filter in force', () => {
    const chips = activeChips({ ...EMPTY_FILTERS, region: 'gb', yieldMin: '4', text: 'bar' });
    expect(chips.map((chip) => chip.label)).toEqual(['“bar”', 'United Kingdom', 'Yield ≥ 4%']);
  });

  it('has none without filters', () => {
    expect(activeChips(EMPTY_FILTERS)).toEqual([]);
  });
});

describe('types and presets', () => {
  it('order a type with no size by ticker, and the others by size', () => {
    expect(defaultSort('INDEX')).toEqual({ key: 'symbol', ascending: true });
    expect(defaultSort('EQUITY')).toEqual({ key: 'market_cap', ascending: false });
  });

  it('only use filters the screener knows, for types it offers', () => {
    const codes = TYPES.map((type) => type.code);
    for (const preset of PRESETS) {
      for (const field of Object.keys(preset.filters)) expect(EMPTY_FILTERS).toHaveProperty(field);
      for (const type of preset.types) expect(codes).toContain(type);
    }
  });
});

describe('formatting', () => {
  it('shows a price in its currency, and a code Intl does not know as plain text', () => {
    expect(formatPrice(12.5, 'USD')).toContain('12.50');
    expect(formatPrice(250.123, 'GBp')).toBe('250.12 GBp');
    expect(formatPrice(null, 'USD')).toBe('—');
  });

  it('shortens a size in dollars', () => {
    expect(formatSize(2.4e12)).toMatch(/2\.4\s?T/i);
    expect(formatSize(null)).toBe('—');
  });
});
