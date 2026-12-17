import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import {
  getPieAssetAllocation,
  getPieCagr,
  getPieMarketCapAllocation,
  getPieSectorAllocation,
} from './pieAllocation.js';

vi.mock('../core/api.js', () => ({ request: vi.fn().mockResolvedValue({ ok: true }) }));

beforeEach(() => vi.mocked(request).mockClear());

describe('pieAllocation', () => {
  it.each(
    /** @type {[string, () => Promise<unknown>, string][]} */ ([
      [
        'sector allocation',
        () => getPieSectorAllocation(3, 4),
        '/users/me/accounts/3/pies/4/sector-allocation',
      ],
      ['cagr', () => getPieCagr(3, 4), '/users/me/accounts/3/pies/4/cagr'],
      [
        'asset allocation',
        () => getPieAssetAllocation(3, 4),
        '/users/me/accounts/3/pies/4/asset-allocation',
      ],
      [
        'market cap allocation',
        () => getPieMarketCapAllocation(3, 4),
        '/users/me/accounts/3/pies/4/market-cap-allocation',
      ],
    ]),
  )('%s', async (_name, call, path) => {
    await expect(call()).resolves.toEqual({ ok: true });
    expect(request).toHaveBeenCalledWith(path);
  });
});
