import { describe, expect, it } from 'vitest';
import {
  NOT_REQUIRED,
  OPTIONAL,
  REQUIRED,
  comparable,
  normalise,
  relevance,
} from './compareTypes.js';

describe('normalise', () => {
  it('lowercases and drops everything but letters', () => {
    expect(normalise('Mutual Fund')).toBe('mutualfund');
    expect(normalise('MUTUALFUND')).toBe('mutualfund');
    expect(normalise(undefined)).toBe('');
  });
});

describe('relevance', () => {
  it('reads the comparison table', () => {
    expect(relevance('ETF', 'Index')).toBe(REQUIRED);
    expect(relevance('etf', 'equity')).toBe(OPTIONAL);
    expect(relevance('currency', 'equity')).toBe(NOT_REQUIRED);
  });

  it('treats different spellings of a type alike', () => {
    expect(relevance('MUTUALFUND', 'Mutual Fund')).toBe(REQUIRED);
  });

  it('offers a type the table has no row for', () => {
    expect(relevance('equity', 'etf')).toBe(OPTIONAL);
    expect(relevance('', '')).toBe(OPTIONAL);
  });
});

describe('comparable', () => {
  it('drops what is not worth comparing and puts the required first', () => {
    const results = [
      { symbol: 'EQ', instrument_type: 'EQUITY' },
      { symbol: 'FX', instrument_type: 'CURRENCY' },
      { symbol: 'ETF', instrument_type: 'ETF' },
      { symbol: 'IDX', instrument_type: 'INDEX' },
    ];
    expect(comparable('ETF', results).map((item) => item.symbol)).toEqual(['ETF', 'IDX', 'EQ']);
  });
});
