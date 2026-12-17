import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import {
  getAccountAssetAllocation,
  getAccountCagr,
  getAccountMarketCapAllocation,
  getAccountSectorAllocation,
} from './accountAllocation.js';

vi.mock('../core/api.js', () => ({ request: vi.fn().mockResolvedValue({ ok: true }) }));

beforeEach(() => vi.mocked(request).mockClear());

describe('accountAllocation', () => {
  it.each(
    /** @type {[string, () => Promise<unknown>, string][]} */ ([
      [
        'sector allocation',
        () => getAccountSectorAllocation(3),
        '/users/me/accounts/3/sector-allocation',
      ],
      [
        'asset allocation',
        () => getAccountAssetAllocation(3),
        '/users/me/accounts/3/asset-allocation',
      ],
      [
        'market cap allocation',
        () => getAccountMarketCapAllocation(3),
        '/users/me/accounts/3/market-cap-allocation',
      ],
      ['cagr', () => getAccountCagr(3), '/users/me/accounts/3/cagr'],
    ]),
  )('%s', async (_name, call, path) => {
    await expect(call()).resolves.toEqual({ ok: true });
    expect(request).toHaveBeenCalledWith(path);
  });
});
