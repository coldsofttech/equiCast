import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { RiskContributors } from './RiskContributors.jsx';

vi.mock('../../../../shared/components/ProBadge/ProBadge.jsx', () => ({ ProBadge: () => null }));

describe('RiskContributors', () => {
  it('lists what each holding adds to the risk', () => {
    render(
      <RiskContributors
        rows={[
          { symbol: 'AAPL', name: 'Apple', level: 4, percent: 30, contribution: 45 },
          { symbol: 'X', name: '', level: null, percent: 5, contribution: 0.05 },
        ]}
      />,
    );
    const [first, second] = screen.getAllByRole('listitem');
    expect(first).toHaveTextContent('Apple45% of the risk, 30% of the value, level 4');
    expect(second).toHaveTextContent('X<0.1% of the risk, 5.0% of the value, not rated');
  });

  it('shows nothing without rows', () => {
    const { container } = render(<RiskContributors rows={[]} />);
    expect(container).toBeEmptyDOMElement();
  });
});
