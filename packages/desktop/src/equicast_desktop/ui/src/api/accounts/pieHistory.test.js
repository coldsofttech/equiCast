import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import {
  getPieSummary,
  getPieToday,
  getPieValueHistory,
  getPieValueIntraday,
} from './pieHistory.js';

vi.mock('../core/api.js', () => ({ request: vi.fn().mockResolvedValue({ ok: true }) }));

beforeEach(() => vi.mocked(request).mockClear());

describe('pieHistory', () => {
  it.each(
    /** @type {[string, () => Promise<unknown>, string][]} */ ([
      [
        'value history',
        () => getPieValueHistory(3, 4),
        '/users/me/accounts/3/pies/4/value-history',
      ],
      [
        'intraday values',
        () => getPieValueIntraday(3, 4, '1h'),
        '/users/me/accounts/3/pies/4/value-history/intraday?interval=1h',
      ],
      ['summary', () => getPieSummary(3, 4), '/users/me/accounts/3/pies/4/summary'],
      ['today', () => getPieToday(3, 4), '/users/me/accounts/3/pies/4/today'],
    ]),
  )('%s', async (_name, call, path) => {
    await expect(call()).resolves.toEqual({ ok: true });
    expect(request).toHaveBeenCalledWith(path);
  });
});
