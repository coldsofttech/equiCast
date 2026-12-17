import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import { getAccountRisk, getPieRisk } from './risk.js';

vi.mock('../core/api.js', () => ({ request: vi.fn().mockResolvedValue({ ok: true }) }));

beforeEach(() => vi.mocked(request).mockClear());

describe('risk', () => {
  it.each(
    /** @type {[string, () => Promise<unknown>, string][]} */ ([
      ['account risk', () => getAccountRisk(3), '/users/me/accounts/3/risk'],
      ['pie risk', () => getPieRisk(3, 4), '/users/me/accounts/3/pies/4/risk'],
    ]),
  )('%s', async (_name, call, path) => {
    await expect(call()).resolves.toEqual({ ok: true });
    expect(request).toHaveBeenCalledWith(path);
  });
});
