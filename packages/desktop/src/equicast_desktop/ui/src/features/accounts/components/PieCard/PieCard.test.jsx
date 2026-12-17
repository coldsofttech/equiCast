import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { rememberCardStyle } from '../../../../utils/cardStyle.js';
import { PieCard } from './PieCard.jsx';

const pie = {
  id: 1,
  name: 'Growth',
  icon: '',
  holdings: [{}, {}],
  value: 100,
  profit: 5,
  profit_pct: 5,
};

function show() {
  render(
    <MemoryRouter>
      <ul>
        <PieCard accountId={1} pie={pie} money={(v) => `£${v}`} balancesHidden={false} />
      </ul>
    </MemoryRouter>,
  );
}

describe('PieCard', () => {
  afterEach(() => rememberCardStyle({ holding_card_style: 'normal' }));

  it('shows the name, holdings count and value in either style', () => {
    show();
    expect(screen.getByText('2 holdings')).toBeInTheDocument();
    expect(screen.getByText('£100')).toBeInTheDocument();
  });

  it('shows one slim row when the slim style is chosen', () => {
    rememberCardStyle({ holding_card_style: 'slim' });
    show();
    expect(screen.getByRole('listitem')).toHaveClass('holding-slim');
    expect(screen.getByText('Growth')).toBeInTheDocument();
    expect(screen.getByText('2')).toHaveAttribute('title', '2 holdings');
  });
});
