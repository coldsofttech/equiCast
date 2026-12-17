import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AccountCompactHeader } from './AccountCompactHeader.jsx';

vi.mock('../../../../icons/Icon.jsx', () => ({ Icon: () => null }));

const account = {
  name: 'ISA',
  icon: 'bs:BsBank',
  account_type: 'Stocks',
  vendor: 'Trading 212',
};
const figures = { value: 1000, profit: 50, profit_pct: 5.26, unpriced_count: 0 };
const money = (/** @type {number} */ amount) => `£${amount}`;

/** @param {Record<string, any>} [overrides] @param {boolean} [hidden] */
const show = (overrides = {}, hidden = false) =>
  render(
    <AccountCompactHeader
      account={{ ...account, ...overrides }}
      metrics={{ data: { ...figures, ...overrides }, error: '', gaveUp: false }}
      hidden={hidden}
      money={money}
      risk={<span>risk chip</span>}
    />,
  );

describe('AccountCompactHeader', () => {
  it('shows the name, chips, risk and figures', () => {
    show();
    expect(screen.getByText('ISA')).toBeInTheDocument();
    expect(screen.getByText('Stocks')).toBeInTheDocument();
    expect(screen.getByText('Trading 212')).toBeInTheDocument();
    expect(screen.getByText('risk chip')).toBeInTheDocument();
    expect(screen.getByText('£1000')).toBeInTheDocument();
    expect(screen.getByText('+£50 (+5.3%)')).toHaveClass('gain');
  });

  it('shows a loss with its sign', () => {
    show({ profit: -20, profit_pct: -2 });
    expect(screen.getByText('-£20 (-2.0%)')).toHaveClass('loss');
  });

  it('leaves out a missing vendor', () => {
    show({ vendor: undefined });
    expect(screen.queryByText('Trading 212')).not.toBeInTheDocument();
  });

  it('shows a placeholder for the profit while holdings are unpriced', () => {
    show({ unpriced_count: 2 });
    expect(screen.getByText('Loading profit / loss…')).toBeInTheDocument();
    expect(screen.queryByText('Loading…')).not.toBeInTheDocument();
  });

  it('shows a placeholder, never NaN, until the figures arrive', () => {
    render(
      <AccountCompactHeader
        account={account}
        metrics={{ data: null, error: '', gaveUp: false }}
        hidden={false}
        money={money}
      />,
    );
    expect(screen.getByRole('status')).toHaveTextContent('Loading figures…');
    expect(screen.queryByText(/NaN/)).not.toBeInTheDocument();
  });

  it('masks the figures when balances are hidden', () => {
    show({}, true);
    expect(screen.getByText('••••••')).toBeInTheDocument();
    expect(screen.getByText('••••')).toBeInTheDocument();
    expect(screen.queryByText('£1000')).not.toBeInTheDocument();
  });
});
