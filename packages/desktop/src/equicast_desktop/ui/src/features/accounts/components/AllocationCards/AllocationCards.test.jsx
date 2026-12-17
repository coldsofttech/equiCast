import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AllocationCards } from './AllocationCards.jsx';

vi.mock('../../../../charts/cagr/CagrCard.jsx', () => ({
  CagrCard: ({ symbol, note }) => <div data-testid="cagr">{`${symbol}: ${note}`}</div>,
}));
vi.mock('../../../../shared/components/HoldingsHeatmap/HeatmapSection.jsx', () => ({
  HeatmapSection: () => <div data-testid="heatmap" />,
}));
vi.mock('../../../../shared/components/SectorAllocation/SectorAllocation.jsx', () => ({
  SectorAllocation: ({ title }) => <div>{title}</div>,
}));
vi.mock('../SectorBreakdown/SectorBreakdown.jsx', () => ({
  SectorBreakdown: () => <div data-testid="sectors" />,
}));

const item = { name: 'Stock', value: 1, percent: 100 };

/** @param {Record<string, any>} [loaders] */
const make = (loaders = {}) => ({
  sectors: vi.fn(),
  assets: vi.fn().mockResolvedValue({ items: [item] }),
  caps: vi.fn().mockResolvedValue({ items: [item] }),
  cagr: vi.fn(),
  ...loaders,
});

/** @param {ReturnType<typeof make>} loaders @param {any[]} [holdings] */
const show = (loaders, holdings = []) =>
  render(<AllocationCards scope="pie-3" subject="pie" loaders={loaders} holdings={holdings} />);

beforeEach(() => vi.clearAllMocks());

describe('AllocationCards', () => {
  it('shows the sector breakdown and the heatmap, and the asset and market cap cards once loaded', async () => {
    show(make());
    expect(screen.getByTestId('sectors')).toBeInTheDocument();
    expect(screen.getByTestId('heatmap')).toBeInTheDocument();
    expect(await screen.findByText('Asset allocation')).toBeInTheDocument();
    expect(screen.getByText('Market cap allocation')).toBeInTheDocument();
  });

  it('leaves out a card with nothing to show, including one that fails to load', async () => {
    const loaders = make({
      assets: vi.fn().mockResolvedValue({ items: [] }),
      caps: vi.fn().mockRejectedValue(new Error('nope')),
    });
    show(loaders);
    await vi.waitFor(() => expect(loaders.caps).toHaveBeenCalled());
    expect(screen.queryByText('Asset allocation')).not.toBeInTheDocument();
    expect(screen.queryByText('Market cap allocation')).not.toBeInTheDocument();
  });

  it('shows the growth card only when shares are held', () => {
    const { unmount } = show(make(), [{ quantity: 0 }]);
    expect(screen.queryByTestId('cagr')).not.toBeInTheDocument();
    unmount();
    show(make(), [{ quantity: 2 }]);
    expect(screen.getByTestId('cagr')).toHaveTextContent('pie-3:');
    expect(screen.getByTestId('cagr')).toHaveTextContent('holding of the pie by');
  });
});
