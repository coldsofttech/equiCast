import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { HoldingCard } from './HoldingCard.jsx';

function renderCard(props = {}) {
  return render(
    <MemoryRouter>
      <ul>
        <HoldingCard ticker="VWRL.L" quantity={2} value="£200.00" {...props}>
          <span>+£10.00</span>
        </HoldingCard>
      </ul>
    </MemoryRouter>,
  );
}

describe('HoldingCard', () => {
  it('shows the ticker, quantity, value and extra lines, with no accessibility violations', async () => {
    const { container } = renderCard({ name: 'Vanguard FTSE All-World' });
    expect(screen.getByText('VWRL.L')).toBeInTheDocument();
    expect(screen.getByText('Vanguard FTSE All-World')).toBeInTheDocument();
    expect(screen.getByText(/^2 shares ·/)).toBeInTheDocument();
    expect(screen.getByText('£200.00')).toBeInTheDocument();
    expect(screen.getByText('+£10.00')).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('links to the holding page, encoding the ticker', () => {
    renderCard({ ticker: 'BTC/USD' });
    expect(screen.getByRole('link', { name: 'BTC/USD holding details' })).toHaveAttribute(
      'href',
      '/holdings/BTC%2FUSD',
    );
  });

  it('uses the singular for one share', () => {
    renderCard({ quantity: 1 });
    expect(screen.getByText(/^1 share ·/)).toBeInTheDocument();
  });

  it('shows a detail after the quantity only when given', () => {
    renderCard({ detail: <span>50.00% / 60.00%</span> });
    expect(screen.getByText('50.00% / 60.00%')).toBeInTheDocument();
  });

  it('marks a delisted holding with a chip', () => {
    renderCard({ delisted: true });
    expect(screen.getByText('Delisted')).toBeInTheDocument();
  });

  it('shows no chip for a live holding', () => {
    renderCard();
    expect(screen.queryByText('Delisted')).not.toBeInTheDocument();
  });
});
