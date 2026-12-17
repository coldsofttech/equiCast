import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import {
  addTransaction,
  changeTransaction,
  deleteTransaction,
  listScopeTransactions,
  listTransactions,
} from './transactions.js';

vi.mock('../core/api.js', () => ({ request: vi.fn().mockResolvedValue({ ok: true }) }));

const values = { trade_date: '2024-01-02', side: 'buy', quantity: 2, price: 10, fx_rate: null };
const base = '/users/me/accounts/3/holdings/BRK.B/transactions';

beforeEach(() => vi.mocked(request).mockClear());

describe('transactions', () => {
  it('lists a holding page with defaults and encodes the ticker', async () => {
    await listTransactions(3, 'BRK.B');
    expect(request).toHaveBeenCalledWith(`${base}?page=1&size=5&sort=date`);
  });

  it('adds the side and ascending flags to the query', async () => {
    await listTransactions(3, 'A/B', {
      page: 2,
      size: 10,
      side: 'sell',
      sort: 'price',
      ascending: true,
    });
    expect(request).toHaveBeenCalledWith(
      '/users/me/accounts/3/holdings/A%2FB/transactions?page=2&size=10&sort=price&side=sell&ascending=true',
    );
  });

  it('lists the whole account when there is no pie', async () => {
    await listScopeTransactions(3, null);
    expect(request).toHaveBeenCalledWith(
      '/users/me/accounts/3/transactions?page=1&size=5&sort=date',
    );
  });

  it('lists one pie', async () => {
    await listScopeTransactions(3, 4, { side: 'buy' });
    expect(request).toHaveBeenCalledWith(
      '/users/me/accounts/3/pies/4/transactions?page=1&size=5&sort=date&side=buy',
    );
  });

  it('adds a trade', async () => {
    await addTransaction(3, 'BRK.B', values);
    expect(request).toHaveBeenCalledWith(base, { method: 'POST', body: JSON.stringify(values) });
  });

  it('changes a trade', async () => {
    await changeTransaction(3, 'BRK.B', 9, values);
    expect(request).toHaveBeenCalledWith(`${base}/9`, {
      method: 'PUT',
      body: JSON.stringify(values),
    });
  });

  it('deletes a trade', async () => {
    await deleteTransaction(3, 'BRK.B', 9);
    expect(request).toHaveBeenCalledWith(`${base}/9`, { method: 'DELETE' });
  });
});
