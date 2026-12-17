import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render } from '@testing-library/react';
import * as api from '../../../../api/accounts/index.js';
import { PieAllocations } from './PieAllocations.jsx';

const cards = vi.hoisted(() => vi.fn(() => null));
vi.mock('../AllocationCards/AllocationCards.jsx', () => ({ AllocationCards: cards }));
vi.mock('../../../../api/accounts/index.js', () => ({
  getPieSectorAllocation: vi.fn(() => 'sectors'),
  getPieAssetAllocation: vi.fn(() => 'assets'),
  getPieMarketCapAllocation: vi.fn(() => 'caps'),
  getPieCagr: vi.fn(() => 'cagr'),
}));

beforeEach(() => cards.mockClear());

describe('PieAllocations', () => {
  it('scopes the cards to the pie and loads each from its endpoint', () => {
    render(<PieAllocations accountId={7} pieId={3} />);
    const props = /** @type {any} */ (cards.mock.calls.at(-1)?.[0]);
    expect(props.scope).toBe('pie-3');
    expect(props.subject).toBe('pie');
    expect([
      props.loaders.sectors(),
      props.loaders.assets(),
      props.loaders.caps(),
      props.loaders.cagr(),
    ]).toEqual(['sectors', 'assets', 'caps', 'cagr']);
    expect(api.getPieSectorAllocation).toHaveBeenCalledWith(7, 3);
    expect(api.getPieCagr).toHaveBeenCalledWith(7, 3);
  });

  it('reloads when the refresh key changes', () => {
    const { rerender } = render(<PieAllocations accountId={7} pieId={3} refreshKey={1} />);
    const first = /** @type {any} */ (cards.mock.lastCall)[0].loaders;
    rerender(<PieAllocations accountId={7} pieId={3} refreshKey={2} />);
    expect(/** @type {any} */ (cards.mock.lastCall)[0].loaders).not.toBe(first);
  });
});
