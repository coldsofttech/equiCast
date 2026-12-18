import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { AccountsCompactHeader } from './AccountsCompactHeader.jsx';

const totals = { value: 1000, profit: 50, profit_pct: 5.26, unpriced_count: 0 };
const money = (/** @type {number} */ amount) => `£${amount}`;

describe('AccountsCompactHeader', () => {
  it('shows the title with the overall value and profit or loss', async () => {
    const { container } = render(
      <AccountsCompactHeader totals={totals} hidden={false} money={money} />,
    );
    expect(screen.getByText('Accounts')).toBeInTheDocument();
    expect(screen.getByText('£1000')).toBeInTheDocument();
    expect(screen.getByText(/£50/)).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('hides the figures when balances are hidden', () => {
    render(<AccountsCompactHeader totals={totals} hidden money={money} />);
    expect(screen.queryByText('£1000')).not.toBeInTheDocument();
    expect(screen.getByText('••••••')).toBeInTheDocument();
  });

  it('shows a placeholder while the totals load', () => {
    render(<AccountsCompactHeader totals={null} hidden={false} money={money} />);
    expect(screen.getByRole('status')).toHaveTextContent('Loading figures…');
  });
});
