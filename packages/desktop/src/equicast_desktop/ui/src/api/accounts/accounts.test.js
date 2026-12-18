import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import {
  commitImport,
  createAccount,
  createHolding,
  createPie,
  getAccount,
  getAccountInfo,
  getAccountMetricDetails,
  getAccountMetrics,
  listAccounts,
  listAccountsPage,
  listHoldings,
  listPies,
  remapImport,
  removeAccount,
  updateAccount,
  updatePie,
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
  ['lists accounts', () => listAccounts(), `/users/me/accounts`],
  [
    'lists a page of accounts',
    () => listAccountsPage(2, 10),
    `/users/me/accounts/page?page=2&size=10`,
  ],
  [
    'lists a sorted page of accounts',
    () => listAccountsPage(1, 5, 'name', 'desc'),
    `/users/me/accounts/page?page=1&size=5&sort=name&order=desc`,
  ],
  [
    'creates an account',
    () => createAccount(account),
    `/users/me/accounts`,
    { method: 'POST', body: JSON.stringify(account) },
  ],
  ['gets an account', () => getAccount(2), `/users/me/accounts/2`],
  ["gets an account's metrics", () => getAccountMetrics(2), `/users/me/accounts/2/metrics`],
  [
    "gets an account's metric details",
    () => getAccountMetricDetails(2),
    `/users/me/accounts/2/metrics/details`,
  ],
  ["gets an account's details", () => getAccountInfo(2), `/users/me/accounts/2/info`],
  [
    'updates an account',
    () => updateAccount(2, account),
    `/users/me/accounts/2`,
    { method: 'PUT', body: JSON.stringify(account) },
  ],
  ['removes an account', () => removeAccount(2), `/users/me/accounts/2`, { method: 'DELETE' }],
  ['lists holdings', () => listHoldings(2), `/users/me/accounts/2/holdings`],
  [
    'creates a holding',
    () => createHolding(2, holding),
    `/users/me/accounts/2/holdings`,
    { method: 'POST', body: JSON.stringify(holding) },
  ],
  ['lists pies', () => listPies(2), `/users/me/accounts/2/pies`],
  [
    'creates a pie',
    () => createPie(2, pie),
    `/users/me/accounts/2/pies`,
    { method: 'POST', body: JSON.stringify(pie) },
  ],
  [
    'updates a pie',
    () => updatePie(2, 3, pie),
    `/users/me/accounts/2/pies/3`,
    { method: 'PATCH', body: JSON.stringify(pie) },
  ],
];

describe('accounts API', () => {
  it.each(cases)('%s', async (_name, call, path, options) => {
    await call();
    expect(request).toHaveBeenCalledWith(...(options ? [path, options] : [path]));
  });
});

describe('import calls', () => {
  beforeEach(() => vi.mocked(request).mockClear());

  it('works a preview out again with the chosen symbols', async () => {
    await remapImport('abc', { VUSA: 'VUSA.L' });

    expect(request).toHaveBeenCalledWith('/users/me/imports/abc/remap', {
      method: 'POST',
      body: JSON.stringify({ mappings: { VUSA: 'VUSA.L' }, destinations: {} }),
    });
  });

  it('commits with the tickers and the chosen symbols', async () => {
    await commitImport('abc', ['AAPL'], { VUSA: 'VUSA.L' });
    await commitImport('abc', null);

    expect(request).toHaveBeenNthCalledWith(1, '/users/me/imports/abc/commit', {
      method: 'POST',
      body: JSON.stringify({ tickers: ['AAPL'], mappings: { VUSA: 'VUSA.L' }, destinations: {} }),
    });
    expect(request).toHaveBeenNthCalledWith(2, '/users/me/imports/abc/commit', {
      method: 'POST',
      body: JSON.stringify({ tickers: null, mappings: {}, destinations: {} }),
    });
  });
});
