import { expect, it } from 'vitest';
import { arrangeRows, mergeRows } from './rows.js';

const rows = mergeRows(
  [
    { symbol: 'AAA', position: 0, note: 'a' },
    { symbol: 'BBB', position: 1, note: '' },
    { symbol: 'CCC', position: 2, note: '' },
  ],
  [
    { symbol: 'AAA', name: 'Alpha', price: 2 },
    { symbol: 'BBB', name: 'Beta', price: null },
    { symbol: 'CCC', name: 'Gamma', price: 5 },
  ],
);
const symbols = (found) => found.map((row) => row.symbol);

it('keeps each item with its figures', () => {
  expect(rows[0]).toMatchObject({ symbol: 'AAA', note: 'a', price: 2 });
});

it('puts rows without a value last in both directions', () => {
  expect(symbols(arrangeRows(rows, '', { key: 'price', ascending: true }))).toEqual([
    'AAA',
    'CCC',
    'BBB',
  ]);
  expect(symbols(arrangeRows(rows, '', { key: 'price', ascending: false }))).toEqual([
    'CCC',
    'AAA',
    'BBB',
  ]);
});

it('filters by symbol or name', () => {
  expect(symbols(arrangeRows(rows, 'gam', { key: 'position', ascending: true }))).toEqual(['CCC']);
});
