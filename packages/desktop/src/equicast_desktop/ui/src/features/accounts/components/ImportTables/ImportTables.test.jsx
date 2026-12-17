import { describe, expect, it, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import { HoldingTable, TradeTable } from './ImportTables.jsx';

vi.mock('../../../../utils/format.js', () => ({
  formatPrice: (/** @type {number} */ value, /** @type {string} */ currency) =>
    `${currency} ${value}`,
}));
vi.mock('../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx', () => ({
  InstrumentIcon: () => null,
  TypeBadge: ({ type }) => <span>{type ?? 'no type'}</span>,
}));

const details = { AAPL: { name: 'Apple', type: 'Equity', icon: '', currency: 'USD' } };

describe('TradeTable', () => {
  const trades = [
    {
      row_number: 1,
      trade_date: '2024-01-02',
      ticker: 'AAPL',
      side: 'BUY',
      no_of_shares: 2,
      price: 10,
      currency: 'USD',
      fx_rate: 0.8,
      fx_rate_date: '2024-01-01',
      average_price: 8,
    },
    {
      row_number: 2,
      trade_date: '2024-02-03',
      ticker: 'XYZ',
      side: 'SELL',
      no_of_shares: 1,
      price: 5,
      currency: null,
    },
  ];

  it('lists each trade with its holding, side and prices', () => {
    render(<TradeTable trades={trades} label="Trades" currency="GBP" details={details} />);
    const [, first, second] = within(screen.getByRole('table', { name: 'Trades' })).getAllByRole(
      'row',
    );
    expect(first).toHaveTextContent('2024-01-02AAPLAppleEquityBuy2USD 100.8GBP 8');
    expect(second).toHaveTextContent('2024-02-03XYZno typeSell1GBP 5–GBP 5');
  });

  it('explains the FX rate with its date', () => {
    render(<TradeTable trades={trades} label="Trades" currency="GBP" details={details} />);
    expect(screen.getByText('0.8')).toHaveAttribute('title', 'Rate on 2024-01-01');
  });
});

describe('HoldingTable', () => {
  it('lists each holding with its shares and average price', () => {
    render(
      <HoldingTable
        holdings={[
          { ticker: 'AAPL', quantity: 3, average_price: 12 },
          { ticker: 'XYZ', quantity: 1, average_price: 4 },
        ]}
        label="Holdings"
        currency="GBP"
        details={details}
      />,
    );
    const [, first, second] = within(screen.getByRole('table', { name: 'Holdings' })).getAllByRole(
      'row',
    );
    expect(first).toHaveTextContent('AAPLAppleEquity3GBP 12');
    expect(second).toHaveTextContent('XYZno type1GBP 4');
  });
});
