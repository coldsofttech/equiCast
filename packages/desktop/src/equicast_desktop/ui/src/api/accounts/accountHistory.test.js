import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import {
  getAccountSummary,
  getAccountValueHistory,
  getAccountValueIntraday,
} from './accountHistory.js';

vi.mock('../core/api.js', () => ({ request: vi.fn().mockResolvedValue({ ok: true }) }));

beforeEach(() => vi.mocked(request).mockClear());

describe('accountHistory', () => {
  it.each(
    /** @type {[string, () => Promise<unknown>, string][]} */ ([
      ['value history', () => getAccountValueHistory(3), '/users/me/accounts/3/value-history'],
      [
        'intraday values',
        () => getAccountValueIntraday(3, '5m'),
        '/users/me/accounts/3/value-history/intraday?interval=5m',
      ],
      ['summary', () => getAccountSummary(3), '/users/me/accounts/3/summary'],
    ]),
  )('%s', async (_name, call, path) => {
    await expect(call()).resolves.toEqual({ ok: true });
    expect(request).toHaveBeenCalledWith(path);
  });
});
