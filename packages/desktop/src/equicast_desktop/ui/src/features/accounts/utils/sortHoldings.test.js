import { afterEach, describe, expect, it } from 'vitest';
import {
  awaitsPrice,
  chooseHoldingSort,
  DEFAULT_HOLDING_SORT,
  loadHoldingSort,
  PIE_SORT_STORAGE_KEY,
  saveHoldingSort,
  sortHoldings,
} from './sortHoldings.js';

afterEach(() => localStorage.clear());

describe('loadHoldingSort and saveHoldingSort', () => {
  it('round-trips a saved sort', () => {
    saveHoldingSort({ key: 'profit', descending: false });
    expect(loadHoldingSort()).toEqual({ key: 'profit', descending: false });
  });

  it('keeps separate sorts under their own storage key', () => {
    saveHoldingSort({ key: 'alphabetical', descending: false }, PIE_SORT_STORAGE_KEY);
    expect(loadHoldingSort(PIE_SORT_STORAGE_KEY).key).toBe('alphabetical');
    expect(loadHoldingSort()).toEqual(DEFAULT_HOLDING_SORT);
  });

  it.each([
    ['nothing stored', null],
    ['unreadable text', 'not json'],
    ['an unknown key', JSON.stringify({ key: 'nope', descending: true })],
    ['a bad direction', JSON.stringify({ key: 'value', descending: 'yes' })],
  ])('falls back to the default for %s', (_name, stored) => {
    if (stored !== null) localStorage.setItem('equicast.holdingSort', stored);
    expect(loadHoldingSort()).toEqual(DEFAULT_HOLDING_SORT);
  });
});

describe('chooseHoldingSort', () => {
  it('flips the active option', () => {
    expect(chooseHoldingSort({ key: 'value', descending: true }, 'value')).toEqual({
      key: 'value',
      descending: false,
    });
  });

  it('starts a new option in its natural direction', () => {
    const current = { key: 'value', descending: true };
    expect(chooseHoldingSort(current, 'alphabetical')).toEqual({
      key: 'alphabetical',
      descending: false,
    });
    expect(chooseHoldingSort(current, 'profit')).toEqual({ key: 'profit', descending: true });
  });
});

describe('sortHoldings', () => {
  const make = (/** @type {Record<string, any>} */ values) => ({
    name: '',
    ticker: 'X',
    value: 0,
    profit: 0,
    profit_pct: 0,
    price: 1,
    ...values,
  });
  const a = make({ ticker: 'A', name: 'banana', value: 10, profit: 5, profit_pct: 1 });
  const b = make({ ticker: 'B', name: 'Apple', value: 30, profit: -5, profit_pct: 3 });
  const c = make({ ticker: 'C', name: '', value: 20, profit: 9, profit_pct: 2 });
  const names = (/** @type {any[]} */ rows) => rows.map((row) => row.ticker);

  it('sorts by name, falling back to the ticker, ignoring case', () => {
    expect(names(sortHoldings([a, b, c], { key: 'alphabetical', descending: false }))).toEqual([
      'B',
      'A',
      'C',
    ]);
    expect(names(sortHoldings([a, b, c], { key: 'alphabetical', descending: true }))).toEqual([
      'C',
      'A',
      'B',
    ]);
  });

  it.each([
    ['value', ['B', 'C', 'A']],
    ['profit', ['C', 'A', 'B']],
    ['profit_pct', ['B', 'C', 'A']],
  ])('sorts by %s, highest first', (key, expected) => {
    expect(names(sortHoldings([a, b, c], { key, descending: true }))).toEqual(expected);
  });

  it('puts holdings still waiting for a price last, either way', () => {
    const waiting = make({ ticker: 'W', price: null, profit: 100 });
    expect(names(sortHoldings([waiting, a], { key: 'profit', descending: true }))).toEqual([
      'A',
      'W',
    ]);
    expect(names(sortHoldings([waiting, a], { key: 'profit', descending: false }))).toEqual([
      'A',
      'W',
    ]);
  });

  it('breaks ties by name and leaves the input alone', () => {
    const input = [make({ ticker: 'Z', value: 1 }), make({ ticker: 'M', value: 1 })];
    expect(names(sortHoldings(input, { key: 'value', descending: true }))).toEqual(['M', 'Z']);
    expect(names(input)).toEqual(['Z', 'M']);
  });
});

describe('awaitsPrice', () => {
  it.each([
    [{ price: null }, true],
    [{ price: undefined }, true],
    [{ price: null, delisted: true }, false],
    [{ price: 0 }, false],
    [{ price: 5 }, false],
  ])('%j is %s', (holding, expected) => {
    expect(awaitsPrice(/** @type {any} */ (holding))).toBe(expected);
  });
});
