import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { HeatmapSection } from './HeatmapSection.jsx';

vi.mock('../AddonSlot/AddonSlot.jsx', () => ({
  AddonSlot: () => <div>Pro heatmap</div>,
}));

const holdings = [{ symbol: 'AAPL', value: 100, quantity: 1 }];

/** @param {boolean} [ready] */
const show = (ready) =>
  render(<HeatmapSection holdings={holdings} instruments={{}} money={String} ready={ready} />);

describe('HeatmapSection', () => {
  it('shows a loading placeholder instead of the add-on until it is ready', () => {
    show(false);
    expect(screen.getByRole('status', { name: 'Holdings heatmap' })).toHaveAttribute(
      'aria-busy',
      'true',
    );
    expect(screen.queryByText('Pro heatmap')).toBeNull();
  });

  it('mounts the add-on once ready, and by default', () => {
    show(true);
    expect(screen.getByText('Pro heatmap')).toBeInTheDocument();
  });

  it('leaves the placeholder out when there is nothing to show', () => {
    render(<HeatmapSection holdings={[]} instruments={{}} money={String} ready={false} />);
    expect(screen.queryByRole('status')).toBeNull();
  });
});
