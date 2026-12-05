import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import { clearIsin, getIsin, refreshCommunityIsins, setIsin } from './isin.js';

vi.mock('../core/api.js', () => ({
  request: vi.fn().mockResolvedValue({ ok: true }),
  remember: vi.fn(/** @param {unknown} value */ (value) => value),
}));

beforeEach(() => vi.mocked(request).mockClear());

/** @type {[name: string, call: () => Promise<unknown>, path: string, options?: RequestInit][]} */
const cases = [
  ['reads an ISIN without instrument details', () => getIsin(1, 'AAPL'), `/users/1/isin/AAPL`],
  [
    'adds only the instrument details that are set',
    () => getIsin(1, 'AAPL', { exchange: 'NMS', name: '' }),
    `/users/1/isin/AAPL?exchange=NMS`,
  ],
  ['encodes the symbol', () => getIsin(1, 'BRK/B'), `/users/1/isin/BRK%2FB`],
  [
    'sets an ISIN',
    () => setIsin(1, 'AAPL', 'NMS', 'US0378331005', { name: 'Apple' }),
    `/users/1/isin/AAPL`,
    {
      method: 'PUT',
      body: JSON.stringify({ isin: 'US0378331005', exchange: 'NMS', name: 'Apple' }),
    },
  ],
  [
    'clears an ISIN for an exchange',
    () => clearIsin(1, 'AAPL', 'N MS'),
    `/users/1/isin/AAPL?exchange=N%20MS`,
    { method: 'DELETE' },
  ],
  [
    'refreshes the community list',
    () => refreshCommunityIsins(),
    `/isin/community/refresh`,
    { method: 'POST' },
  ],
];

describe('ISIN API', () => {
  it.each(cases)('%s', async (_name, call, path, options) => {
    await call();
    expect(request).toHaveBeenCalledWith(...(options ? [path, options] : [path]));
  });
});
