import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render } from '@testing-library/react';
import * as api from '../../../../api/accounts/index.js';
import { AccountValueChart } from './AccountValueChart.jsx';

const chart = vi.hoisted(() => vi.fn(() => null));
vi.mock('../../../../charts/value/ValueChart.jsx', () => ({ ValueChart: chart }));
vi.mock('../../../../api/accounts/index.js', () => ({
  getAccountValueHistory: vi.fn(() => 'history'),
  getAccountValueIntraday: vi.fn(() => 'intraday'),
  listAccounts: vi.fn(),
}));

const lastProps = () => /** @type {any} */ (chart.mock.calls.at(-1)?.[0]);

beforeEach(() => {
  chart.mockClear();
  vi.mocked(api.listAccounts).mockResolvedValue([
    { id: 1, name: 'ISA', icon: 'bs:BsBank', account_type: 'Stocks' },
    { id: 2, name: 'SIPP', icon: null, account_type: 'Pension' },
  ]);
});

describe('AccountValueChart', () => {
  it('offers the other accounts for comparison', async () => {
    render(<AccountValueChart user={{ id: 1 }} accountId={1} accountName="ISA" />);
    await vi.waitFor(() => expect(lastProps().compareItems).toHaveLength(1));
    expect(lastProps().compareItems).toEqual([
      { id: '2', label: 'SIPP', icon: null, group: 'Pension' },
    ]);
  });

  it('offers no comparison when the accounts cannot be listed', async () => {
    vi.mocked(api.listAccounts).mockRejectedValue(new Error('offline'));
    render(<AccountValueChart user={{ id: 1 }} accountId={1} accountName="ISA" />);
    await vi.waitFor(() => expect(api.listAccounts).toHaveBeenCalled());
    expect(lastProps().compareItems).toEqual([]);
  });

  it('loads the account and the account to compare through the API', () => {
    render(<AccountValueChart user={{ id: 1 }} accountId={1} accountName="ISA" />);
    expect(lastProps().loadDaily()).toBe('history');
    expect(lastProps().loadIntraday('5m')).toBe('intraday');
    lastProps().loadCompare('2');
    expect(api.getAccountValueHistory).toHaveBeenLastCalledWith(2);
    expect(api.getAccountValueIntraday).toHaveBeenCalledWith(1, '5m');
  });

  it('uses the user settings, with defaults', () => {
    const { rerender } = render(
      <AccountValueChart
        user={{ id: 1, currency: 'USD', live_refresh_minutes: 10, default_period: '1Y' }}
        accountId={1}
        accountName="ISA"
      />,
    );
    expect(lastProps()).toMatchObject({
      name: 'ISA',
      noun: 'account',
      currency: 'USD',
      refreshMinutes: 10,
      defaultPeriod: '1Y',
    });
    rerender(<AccountValueChart user={{ id: 1 }} accountId={1} accountName="ISA" />);
    expect(lastProps()).toMatchObject({ currency: 'GBP', refreshMinutes: 5, defaultPeriod: 'MAX' });
  });
});
