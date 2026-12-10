import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useHoldingAccounts } from './useHoldingAccounts.js';

const api = vi.hoisted(() => ({ useOwnedShares: vi.fn() }));
vi.mock('../components/OwnedShares/useOwnedShares.js', () => api);

/**
 * @param {number} accountId
 * @param {number} quantity
 */
const row = (accountId, quantity) => ({
  accountId,
  accountName: `Account ${accountId}`,
  quantity,
  invested: quantity * 10,
  value: quantity * 10,
  price: null,
  basePrice: null,
  baseCost: null,
  listingCurrency: '',
});

/** @param {ReturnType<typeof row>[]} rows */
function renderAccounts(rows) {
  api.useOwnedShares.mockReturnValue({ rows, reload: vi.fn() });
  return renderHook(() => useHoldingAccounts('ANT')).result.current;
}

describe('useHoldingAccounts', () => {
  beforeEach(() => vi.clearAllMocks());

  it('keeps an account with no shares, without figures', () => {
    const result = renderAccounts([row(1, 0)]);
    expect(result.account?.name).toBe('Account 1');
    expect(result.owned).toBeUndefined();
    expect(result.ownedRows).toEqual([]);
  });

  it('shows an account with shares before an empty one', () => {
    const result = renderAccounts([row(1, 0), row(2, 3)]);
    expect(result.accounts.map((item) => item.id)).toEqual([1, 2]);
    expect(result.owned?.id).toBe(2);
    expect(result.ownedRows).toHaveLength(1);
  });
});
