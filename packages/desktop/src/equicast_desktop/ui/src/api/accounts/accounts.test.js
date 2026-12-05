import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import {
  createAccount,
  createHolding,
  createPie,
  getAccount,
  listAccounts,
  listHoldings,
  listPies,
  removeAccount,
  updateAccount,
} from './accounts.js';

vi.mock('../core/api.js', () => ({
  request: vi.fn().mockResolvedValue({ ok: true }),
  remember: vi.fn(/** @param {unknown} value */ (value) => value),
}));

const account = {
  name: 'ISA',
  description: 'Tax-free',
  account_type: 'isa',
  vendor: 'Trading 212',
  icon: null,
};
const holding = {
  ticker: 'AAPL',
  name: 'Apple',
  exchange: 'NMS',
  instrument_type: 'EQUITY',
  website: 'https://apple.com',
};
const pie = { name: 'Tech', description: 'Tech stocks', icon: null };

beforeEach(() => vi.mocked(request).mockClear());

/** @type {[name: string, call: () => Promise<unknown>, path: string, options?: RequestInit][]} */
const cases = [
  ['lists accounts', () => listAccounts(1), `/users/1/accounts`],
  [
    'creates an account',
    () => createAccount(1, account),
    `/users/1/accounts`,
    { method: 'POST', body: JSON.stringify(account) },
  ],
  ['gets an account', () => getAccount(1, 2), `/users/1/accounts/2`],
  [
    'updates an account',
    () => updateAccount(1, 2, account),
    `/users/1/accounts/2`,
    { method: 'PUT', body: JSON.stringify(account) },
  ],
  ['removes an account', () => removeAccount(1, 2), `/users/1/accounts/2`, { method: 'DELETE' }],
  ['lists holdings', () => listHoldings(1, 2), `/users/1/accounts/2/holdings`],
  [
    'creates a holding',
    () => createHolding(1, 2, holding),
    `/users/1/accounts/2/holdings`,
    { method: 'POST', body: JSON.stringify(holding) },
  ],
  ['lists pies', () => listPies(1, 2), `/users/1/accounts/2/pies`],
  [
    'creates a pie',
    () => createPie(1, 2, pie),
    `/users/1/accounts/2/pies`,
    { method: 'POST', body: JSON.stringify(pie) },
  ],
];

describe('accounts API', () => {
  it.each(cases)('%s', async (_name, call, path, options) => {
    await call();
    expect(request).toHaveBeenCalledWith(...(options ? [path, options] : [path]));
  });
});
