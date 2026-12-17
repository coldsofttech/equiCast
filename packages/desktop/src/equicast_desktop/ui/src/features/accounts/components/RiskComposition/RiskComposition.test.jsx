import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { RiskComposition } from './RiskComposition.jsx';

vi.mock('../../../../shared/components/ProBadge/ProBadge.jsx', () => ({ ProBadge: () => null }));

const rows = [
  { level: 2, name: 'Low', percent: 60 },
  { level: null, name: 'Not rated', percent: 5 },
  { level: 5, name: 'High', percent: 0 },
  { level: 4, name: 'Medium', percent: 35 },
];

describe('RiskComposition', () => {
  it('lists the levels that hold value with their shares', () => {
    render(<RiskComposition rows={rows} />);
    const items = screen.getAllByRole('listitem').map((item) => item.textContent);
    expect(items).toEqual(['Low60%', 'Not rated5.0%', 'Medium35%']);
  });

  it('draws each level as a bar that starts where the one before ends', () => {
    const { container } = render(<RiskComposition rows={rows} />);
    const bars = [...container.querySelectorAll('rect')];
    expect(bars.map((bar) => bar.getAttribute('x'))).toEqual(['0', '60', '65']);
    expect(bars.map((bar) => bar.getAttribute('width'))).toEqual(['60', '5', '35']);
    expect(bars[1]).toHaveAttribute('data-level', 'none');
  });
});
