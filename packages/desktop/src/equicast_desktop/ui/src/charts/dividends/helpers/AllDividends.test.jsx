import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AllDividends } from './AllDividends.jsx';

const year = new Date().getFullYear();
/**
 * @param {string} date
 * @param {number} amount
 */
const payment = (date, amount) => ({ date, amount, currency: 'GBP' });

// Oldest first, as the API returns them.
const payments = [
  payment(`${year - 1}-03-01`, 1),
  payment(`${year - 1}-09-01`, 3),
  payment(`${year}-03-01`, 2),
];

/** @returns {string[]} the table's ex-dividend dates, top to bottom */
const rowDates = () =>
  screen
    .getAllByRole('rowheader')
    .map((cell) => cell.textContent ?? '');

describe('AllDividends', () => {
  it('summarises the payments in the default period', () => {
    render(<AllDividends payments={payments} currency="GBP" />);
    expect(screen.getByText(/3 payments/)).toBeInTheDocument();
    expect(screen.getByRole('table')).toBeInTheDocument();
  });

  it('sorts the table by amount', async () => {
    const user = userEvent.setup();
    render(<AllDividends payments={payments} currency="GBP" />);
    await user.click(screen.getByRole('button', { name: 'Highest amount' }));
    const cells = within(screen.getByRole('table')).getAllByRole('cell');
    expect(cells[0]).toHaveTextContent('3.00');
    await user.click(screen.getByRole('button', { name: 'Lowest amount' }));
    expect(within(screen.getByRole('table')).getAllByRole('cell')[0]).toHaveTextContent('1.00');
  });

  it('filters to a single year and clears it with All', async () => {
    const user = userEvent.setup();
    render(<AllDividends payments={payments} currency="GBP" />);
    await user.click(screen.getByRole('button', { name: String(year - 1) }));
    expect(rowDates()).toHaveLength(2);
    expect(screen.getByText(/2 payments/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'All' }));
    expect(rowDates()).toHaveLength(3);
  });

  it('switches the chart between per payment and per year', async () => {
    const user = userEvent.setup();
    render(<AllDividends payments={payments} currency="GBP" />);
    expect(screen.getByRole('img', { name: /per payment/i })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Per year' }));
    expect(screen.getByRole('img', { name: /per year/i })).toBeInTheDocument();
  });

  it('shows a message when the period holds no payments', () => {
    render(<AllDividends payments={[]} currency="GBP" />);
    expect(screen.getByText('No dividends in this period.')).toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<AllDividends payments={payments} currency="GBP" />);
    expect(await axe(container)).toHaveNoViolations();
  });
});
