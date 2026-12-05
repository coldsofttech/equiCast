import { beforeEach, describe, expect, it, vi } from 'vitest';
import { remember, request } from '../core/api.js';
import {
  changePassword,
  deleteAccount,
  getRecovery,
  setRecovery,
  updateProfile,
  updateSettings,
} from './users.js';

vi.mock('../core/api.js', () => ({
  request: vi.fn().mockResolvedValue({ ok: true }),
  remember: vi.fn(/** @param {unknown} value */ (value) => value),
}));

const recovery = [{ question: 1, answer: 'blue' }];
const profile = { username: 'ann', first_name: 'Ann', last_name: 'Lee', picture: null };
const settings = {
  currency: 'GBP',
  transaction_type: 'buy',
  tax_residency: 'GB',
  income_tax_band: 'basic',
  news_days: 7,
  market_provider: 'yahoo',
};

beforeEach(() => vi.mocked(request).mockClear());

/** @type {[name: string, call: () => Promise<unknown>, path: string, options?: RequestInit][]} */
const cases = [
  ['reads the recovery', () => getRecovery(7), `/users/7/recovery`],
  [
    'sets the recovery',
    () => setRecovery(7, recovery),
    `/users/7/recovery`,
    { method: 'PUT', body: JSON.stringify({ recovery }) },
  ],
  [
    'updates the profile',
    () => updateProfile(7, profile),
    `/users/7/profile`,
    { method: 'PUT', body: JSON.stringify(profile) },
  ],
  [
    'changes the password with snake_case',
    () => changePassword(7, 'old', 'new'),
    `/users/7/password`,
    { method: 'PUT', body: JSON.stringify({ current_password: 'old', new_password: 'new' }) },
  ],
  [
    'deletes the account with the password',
    () => deleteAccount(7, 'pw'),
    `/users/7`,
    { method: 'DELETE', body: JSON.stringify({ password: 'pw' }) },
  ],
  [
    'updates the settings',
    () => updateSettings(7, settings),
    `/users/7/settings`,
    { method: 'PUT', body: JSON.stringify(settings) },
  ],
];

describe('users API', () => {
  it.each(cases)('%s', async (_name, call, path, options) => {
    await call();
    expect(request).toHaveBeenCalledWith(...(options ? [path, options] : [path]));
  });
});

it('remembers the user returned by updateSettings', async () => {
  await updateSettings(7, settings);
  expect(remember).toHaveBeenCalledWith({ ok: true });
});
