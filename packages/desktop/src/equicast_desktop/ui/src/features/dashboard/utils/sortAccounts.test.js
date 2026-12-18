import { describe, expect, it } from 'vitest';
import { topAccounts } from './sortAccounts.js';

const make = (/** @type {number} */ id, /** @type {object} */ extra) => ({
  id,
  value: 100,
  cost: 100,
  profit: 0,
  profit_pct: 0,
  holdings_count: 1,
  ...extra,
});
const ids = (/** @type {{ id: number }[]} */ list) => list.map((account) => account.id);

describe('topAccounts', () => {
  const accounts = [
    make(1, { value: 300, cost: 100, profit: 200, profit_pct: 200, holdings_count: 2 }),
    make(2, { value: 500, cost: 600, profit: -100, profit_pct: -16, holdings_count: 9 }),
    make(3, { value: 200, cost: 150, profit: 50, profit_pct: 33, holdings_count: 5 }),
  ];

  it.each([
    ['value', [2, 1, 3]],
    ['invested', [2, 3, 1]],
    ['profit', [1, 3, 2]],
    ['loss', [2, 3, 1]],
    ['return_best', [1, 3, 2]],
    ['return_worst', [2, 3, 1]],
    ['holdings', [2, 3, 1]],
  ])('ranks by %s', (sort, expected) => {
    expect(ids(topAccounts(accounts, sort, 3))).toEqual(expected);
  });

  it('ranks by the size of the day change and puts unknown changes last', () => {
    const day = [
      make(1, { today_change: 5 }),
      make(2, { today_change: null }),
      make(3, { today_change: -20 }),
    ];
    expect(ids(topAccounts(day, 'day_change', 3))).toEqual([3, 1, 2]);
  });

  it('cuts the list to the count without changing the original', () => {
    const copy = [...accounts];
    expect(ids(topAccounts(accounts, 'value', 2))).toEqual([2, 1]);
    expect(accounts).toEqual(copy);
  });

  it('ranks by value for an unknown sort and keeps the larger account first on a tie', () => {
    expect(ids(topAccounts(accounts, 'nonsense', 1))).toEqual([2]);
    const tied = [make(1, { value: 10, profit: 1 }), make(2, { value: 20, profit: 1 })];
    expect(ids(topAccounts(tied, 'profit', 2))).toEqual([2, 1]);
  });
});
