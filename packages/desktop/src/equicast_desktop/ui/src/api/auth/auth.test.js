import { beforeEach, describe, expect, it, vi } from 'vitest';
import { remember, request } from '../core/api.js';
import {
  authStatus,
  login,
  recoveryPrompt,
  recoveryQuestions,
  register,
  resetPassword,
  verifyRecovery,
} from './auth.js';

vi.mock('../core/api.js', () => ({
  request: vi.fn(async (path) =>
    path === '/auth/login' ? { token: 't', user: { ok: true } } : { ok: true },
  ),
  remember: vi.fn(/** @param {unknown} value */ (value) => value),
}));

beforeEach(() => vi.mocked(request).mockClear());

/** @type {[name: string, call: () => Promise<unknown>, path: string, options?: RequestInit][]} */
const cases = [
  ['reads the status', () => authStatus(), `/auth/status`],
  ['reads the recovery questions', () => recoveryQuestions(), `/auth/recovery/questions`],
  [
    'encodes the username for the recovery prompt',
    () => recoveryPrompt('a b'),
    `/auth/recovery/a%20b`,
  ],
  [
    'verifies recovery answers',
    () => verifyRecovery('ann', ['x']),
    `/auth/recovery/verify`,
    { method: 'POST', body: JSON.stringify({ username: 'ann', answers: ['x'] }) },
  ],
  [
    'resets the password with snake_case',
    () => resetPassword('ann', ['x'], 'pw2'),
    `/auth/recovery/reset`,
    {
      method: 'POST',
      body: JSON.stringify({ username: 'ann', answers: ['x'], new_password: 'pw2' }),
    },
  ],
  [
    'registers',
    () => register('ann', 'pw', []),
    `/auth/register`,
    { method: 'POST', body: JSON.stringify({ username: 'ann', password: 'pw', recovery: [] }) },
  ],
  [
    'logs in',
    () => login('ann', 'pw'),
    `/auth/login`,
    { method: 'POST', body: JSON.stringify({ username: 'ann', password: 'pw' }) },
  ],
];

describe('auth API', () => {
  it.each(cases)('%s', async (_name, call, path, options) => {
    await call();
    expect(request).toHaveBeenCalledWith(...(options ? [path, options] : [path]));
  });
});

describe('auth API user handling', () => {
  it.each([
    ['register', () => register('ann', 'pw', [])],
    ['login', () => login('ann', 'pw')],
  ])('%s remembers the signed-in user', async (_name, call) => {
    await call();
    expect(remember).toHaveBeenCalledWith({ ok: true });
  });
});
