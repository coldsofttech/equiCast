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
  ['reads the recovery', () => getRecovery(), `/users/me/recovery`],
  [
    'sets the recovery',
    () => setRecovery(recovery),
    `/users/me/recovery`,
    { method: 'PUT', body: JSON.stringify({ recovery }) },
  ],
  [
    'updates the profile',
    () => updateProfile(profile),
    `/users/me/profile`,
    { method: 'PUT', body: JSON.stringify(profile) },
  ],
  [
    'changes the password with snake_case',
    () => changePassword('old', 'new'),
    `/users/me/password`,
    { method: 'PUT', body: JSON.stringify({ current_password: 'old', new_password: 'new' }) },
  ],
  [
    'deletes the account with the password',
    () => deleteAccount('pw'),
    `/users/me`,
    { method: 'DELETE', body: JSON.stringify({ password: 'pw' }) },
  ],
  [
    'updates the settings',
    () => updateSettings(settings),
    `/users/me/settings`,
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
  await updateSettings(settings);
  expect(remember).toHaveBeenCalledWith({ ok: true });
});
