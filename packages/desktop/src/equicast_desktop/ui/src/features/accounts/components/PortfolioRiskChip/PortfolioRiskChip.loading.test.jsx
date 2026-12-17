import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { PortfolioRiskChip } from './PortfolioRiskChip.jsx';

describe('PortfolioRiskChip while it loads', () => {
  it('shows a shimmering chip that announces the loading', () => {
    const { container } = render(<PortfolioRiskChip data={null} failed={false} />);
    expect(screen.getByRole('status')).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByText('Loading risk…')).toBeInTheDocument();
    expect(container.querySelector('.skeleton-block')).toBeInTheDocument();
  });

  it('says so, without shimmering, when the risk could not be loaded', () => {
    const { container } = render(<PortfolioRiskChip data={null} failed />);
    expect(screen.getByText('Risk unavailable')).toBeInTheDocument();
    expect(container.querySelector('.skeleton-block')).not.toBeInTheDocument();
  });
});
