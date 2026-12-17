import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render } from '@testing-library/react';
import * as api from '../../../../api/accounts/index.js';
import { AccountAllocations } from './AccountAllocations.jsx';

const cards = vi.hoisted(() => vi.fn(() => null));
vi.mock('../AllocationCards/AllocationCards.jsx', () => ({ AllocationCards: cards }));
vi.mock('../../../../api/accounts/index.js', () => ({
  getAccountSectorAllocation: vi.fn(() => 'sectors'),
  getAccountAssetAllocation: vi.fn(() => 'assets'),
  getAccountMarketCapAllocation: vi.fn(() => 'caps'),
  getAccountCagr: vi.fn(() => 'cagr'),
}));

beforeEach(() => cards.mockClear());

describe('AccountAllocations', () => {
  it('scopes the cards to the account and loads each from its endpoint', () => {
    render(<AccountAllocations accountId={7} money={String} />);
    const props = /** @type {any} */ (cards.mock.calls.at(-1)?.[0]);
    expect(props.scope).toBe('account-7');
    expect(props.subject).toBe('account');
    expect(props.money).toBe(String);
    expect([
      props.loaders.sectors(),
      props.loaders.assets(),
      props.loaders.caps(),
      props.loaders.cagr(),
    ]).toEqual(['sectors', 'assets', 'caps', 'cagr']);
    expect(api.getAccountSectorAllocation).toHaveBeenCalledWith(7);
    expect(api.getAccountCagr).toHaveBeenCalledWith(7);
  });

  it('gives new loaders only when the account or refresh key changes', () => {
    const { rerender } = render(<AccountAllocations accountId={7} refreshKey={1} />);
    const first = /** @type {any} */ (cards.mock.lastCall)[0].loaders;
    rerender(<AccountAllocations accountId={7} refreshKey={1} />);
    expect(/** @type {any} */ (cards.mock.lastCall)[0].loaders).toBe(first);
    rerender(<AccountAllocations accountId={7} refreshKey={2} />);
    expect(/** @type {any} */ (cards.mock.lastCall)[0].loaders).not.toBe(first);
  });
});
