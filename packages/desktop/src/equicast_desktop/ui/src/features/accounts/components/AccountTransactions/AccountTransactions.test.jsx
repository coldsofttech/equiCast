import { describe, expect, it, vi } from 'vitest';
import { render } from '@testing-library/react';
import { AccountTransactions } from './AccountTransactions.jsx';

const transactions = vi.hoisted(() => vi.fn(() => null));
vi.mock('../../../../shared/components/Transactions/Transactions.jsx', () => ({
  Transactions: transactions,
}));

describe('AccountTransactions', () => {
  it('offers everything held, with currencies from direct holdings or pies', () => {
    const onChanged = vi.fn();
    render(
      <AccountTransactions
        accountId={4}
        combined={[{ symbol: 'AAPL' }, { symbol: 'VOD' }, { symbol: 'NEW' }]}
        holdings={[{ ticker: 'AAPL', base_currency: 'USD' }]}
        pies={[
          { id: 1, name: 'UK', holdings: [{ symbol: 'VOD', base_currency: 'GBP' }] },
          { id: 2, name: 'Empty', holdings: [] },
        ]}
        currency="GBP"
        balancesHidden
        onChanged={onChanged}
      />,
    );
    const props = /** @type {any} */ (transactions.mock.calls.at(-1)?.[0]);
    expect(props.choices).toEqual([
      { symbol: 'AAPL', currency: 'USD' },
      { symbol: 'VOD', currency: 'GBP' },
      { symbol: 'NEW', currency: undefined },
    ]);
    expect(props.held).toEqual(['AAPL']);
    expect(props.pies).toEqual([
      { id: 1, name: 'UK' },
      { id: 2, name: 'Empty' },
    ]);
    expect(props.accountId).toBe(4);
    expect(props.currency).toBe('GBP');
    expect(props.balancesHidden).toBe(true);
    expect(props.onChanged).toBe(onChanged);
  });
});
