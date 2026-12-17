import { describe, expect, it } from 'vitest';
import { accountDataKey } from './accountDataKey.js';

const held = (ticker, quantity, price = 1) => ({ ticker, quantity, price });
const pie = (id, ...items) => ({
  id,
  holdings: items.map(([symbol, quantity]) => ({ symbol, quantity })),
});

describe('accountDataKey', () => {
  it('is null until the account has loaded', () => {
    expect(accountDataKey(null, [], [], 0)).toBeNull();
  });

  it('stays the same while only prices change', () => {
    const account = { unpriced_count: 2 };
    const before = accountDataKey(account, [held('A', 1, null), held('B', 1, null)], [], 0);
    const during = accountDataKey(account, [held('A', 1, 5), held('B', 1, null)], [], 0);
    expect(during).toBe(before);
  });

  it('changes once when the last price arrives', () => {
    const pricing = accountDataKey({ unpriced_count: 1 }, [held('A', 1, null)], [], 0);
    const priced = accountDataKey({ unpriced_count: 0 }, [held('A', 1, 5)], [], 0);
    expect(priced).not.toBe(pricing);
  });

  it('changes when a quantity, a holding or a pie changes', () => {
    const account = { unpriced_count: 0 };
    const base = accountDataKey(account, [held('A', 1)], [pie(1, ['B', 2])], 0);
    expect(accountDataKey(account, [held('A', 2)], [pie(1, ['B', 2])], 0)).not.toBe(base);
    expect(accountDataKey(account, [held('A', 1), held('C', 1)], [pie(1, ['B', 2])], 0)).not.toBe(
      base,
    );
    expect(accountDataKey(account, [held('A', 1)], [pie(1, ['B', 3])], 0)).not.toBe(base);
  });

  it('changes when the version goes up', () => {
    const account = { unpriced_count: 0 };
    expect(accountDataKey(account, [], [], 1)).not.toBe(accountDataKey(account, [], [], 0));
  });

  it('treats a delisted holding without a price as priced', () => {
    const delisted = { ticker: 'D', quantity: 1, price: null, delisted: true };
    expect(accountDataKey({ unpriced_count: 0 }, [delisted], [], 0)).toContain('|priced|');
  });
});
