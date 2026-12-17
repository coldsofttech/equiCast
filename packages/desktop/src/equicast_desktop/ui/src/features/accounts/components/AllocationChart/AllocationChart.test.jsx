import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AllocationChart, sliceColor } from './AllocationChart.jsx';

describe('AllocationChart', () => {
  it('describes the allocations and totals them', () => {
    const { container } = render(
      <AllocationChart
        slices={[
          { symbol: 'AAPL', pct: 60 },
          { symbol: 'MSFT', pct: 25.5 },
        ]}
      />,
    );
    expect(
      screen.getByRole('img', { name: 'Allocations: AAPL 60.00%, MSFT 25.50%' }),
    ).toBeInTheDocument();
    expect(container.querySelector('.allocation-chart-total')).toHaveTextContent('86%');
    expect(container.querySelectorAll('circle[stroke]')).toHaveLength(2);
  });

  it('starts each arc where the one before it ends', () => {
    const { container } = render(
      <AllocationChart
        slices={[
          { symbol: 'A', pct: 30 },
          { symbol: 'B', pct: 20 },
        ]}
      />,
    );
    const [first, second] = container.querySelectorAll('circle[stroke]');
    expect(first).toHaveAttribute('stroke-dashoffset', '25');
    expect(second).toHaveAttribute('stroke-dashoffset', '-5');
    expect(second).toHaveAttribute('stroke', sliceColor(1));
  });

  it('scales down allocations that add up to more than 100', () => {
    const { container } = render(
      <AllocationChart
        slices={[
          { symbol: 'A', pct: 100 },
          { symbol: 'B', pct: 100 },
        ]}
      />,
    );
    const [first] = container.querySelectorAll('circle[stroke]');
    expect(first).toHaveAttribute('stroke-dasharray', '50 50');
  });

  it('skips empty slices and says when there are none', () => {
    const { container } = render(<AllocationChart slices={[{ symbol: 'A', pct: 0 }]} />);
    expect(container.querySelectorAll('circle[stroke]')).toHaveLength(0);
    expect(screen.getByRole('img', { name: 'Allocations: A 0.00%' })).toBeInTheDocument();
  });

  it('labels an empty chart', () => {
    render(<AllocationChart slices={[]} />);
    expect(screen.getByRole('img', { name: 'No allocations' })).toBeInTheDocument();
  });

  it('gives neighbouring slices different colours', () => {
    expect(sliceColor(0)).not.toBe(sliceColor(1));
  });
});
