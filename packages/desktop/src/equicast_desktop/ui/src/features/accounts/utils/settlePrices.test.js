import { describe, expect, it } from 'vitest';
import { settled } from './settlePrices.js';

const state = (gaveUp) => ({
  gaveUp,
  account: { unpriced_count: 2 },
  holdings: [
    { ticker: 'A', price: 5 },
    { ticker: 'B', price: null },
    { ticker: 'C', price: null, delisted: true },
  ],
  pies: [{ id: 1, holdings: [{ ticker: 'B', price: null }] }],
});

describe('settled', () => {
  it('returns the state as it is while the page is still asking', () => {
    const before = state(false);
    expect(settled(before)).toBe(before);
  });

  it('marks holdings still without a price and clears the unpriced count once it gave up', () => {
    const after = settled(state(true));
    expect(after.account.unpriced_count).toBe(0);
    expect(after.holdings.map((h) => h.noPrice)).toEqual([undefined, true, undefined]);
    expect(after.pies[0].holdings[0].noPrice).toBe(true);
  });
});
