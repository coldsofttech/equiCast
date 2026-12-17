import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { TodayChange } from './TodayChange.jsx';

const money = (/** @type {number} */ amount) => `£${amount.toFixed(2)}`;
const today = (/** @type {number | null} */ change, /** @type {number | null} */ pct) => ({
  today_change: change,
  today_pct: pct,
  updated: new Date(2026, 0, 5, 10, 30),
});

describe('TodayChange', () => {
  it('shows a gain with its percentage', () => {
    render(<TodayChange today={today(2.5, 1.25)} hidden={false} money={money} />);
    const status = screen.getByRole('status', { name: "Today's change" });
    expect(status).toHaveTextContent('+£2.50');
    expect(status).toHaveTextContent('1.25%');
  });

  it('shows a loss with a minus sign', () => {
    render(<TodayChange today={today(-3, -0.5)} hidden={false} money={money} />);
    expect(screen.getByRole('status')).toHaveTextContent('-£3.00');
  });

  it('hides the amount when balances are hidden', () => {
    render(<TodayChange today={today(2.5, 1)} hidden money={money} />);
    expect(screen.getByRole('status')).not.toHaveTextContent('£2.50');
  });

  it('shows nothing when there is no change to report', () => {
    render(<TodayChange today={today(null, null)} hidden={false} money={money} />);
    expect(screen.queryByRole('status')).toBeNull();
  });
});
