import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, renderHook } from '@testing-library/react';
import { useRiskChip } from './useRiskChip.jsx';
import { usePortfolioRisk } from './usePortfolioRisk.js';

vi.mock('./usePortfolioRisk.js', () => ({ usePortfolioRisk: vi.fn() }));
vi.mock('../components/PortfolioRiskChip/PortfolioRiskChip.jsx', () => ({
  PortfolioRiskChip: ({ view, data }) => <span data-testid="chip">{`${view} ${data?.level}`}</span>,
}));

beforeEach(() =>
  vi
    .mocked(usePortfolioRisk)
    .mockReturnValue({ data: /** @type {any} */ ({ level: 3 }), failed: false }),
);

describe('useRiskChip', () => {
  it('returns the chip, in the chosen view, when something is held', () => {
    const { result } = renderHook(() => useRiskChip(4, 9, 1, [{ quantity: 2 }], 'single'));
    const { getByTestId } = render(result.current);
    expect(getByTestId('chip')).toHaveTextContent('single 3');
    expect(usePortfolioRisk).toHaveBeenCalledWith(4, 9, 1);
  });

  it('returns null and loads nothing when nothing is held', () => {
    const { result } = renderHook(() => useRiskChip(4, 9, 1, [{ quantity: 0 }], 'single'));
    expect(result.current).toBeNull();
    expect(usePortfolioRisk).toHaveBeenCalledWith(4, 9, null);
  });
});
