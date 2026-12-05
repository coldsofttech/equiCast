import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import {
  getScreenerExchanges,
  getScreenerIndustries,
  getScreenerSectors,
  getScreenerStatus,
  refreshScreener,
  screenMarket,
  setScreenerRefreshMode,
  setScreenerThreads,
} from './screener.js';

vi.mock('../core/api.js', () => ({
  request: vi.fn().mockResolvedValue({ ok: true }),
  remember: vi.fn(/** @param {unknown} value */ (value) => value),
}));

beforeEach(() => vi.mocked(request).mockClear());

/** @type {[name: string, call: () => Promise<unknown>, path: string, options?: RequestInit][]} */
const cases = [
  [
    'screens the market',
    () => screenMarket(new URLSearchParams('a=1&b=2')),
    `/market/screener?a=1&b=2`,
  ],
  [
    'lists exchanges without a region',
    () => getScreenerExchanges('stock'),
    `/market/screener/exchanges?type=stock`,
  ],
  [
    'lists exchanges for an encoded region',
    () => getScreenerExchanges('stock', 'North America'),
    `/market/screener/exchanges?type=stock&region=North%20America`,
  ],
  ['lists sectors', () => getScreenerSectors(), `/market/screener/sectors`],
  ['lists all industries', () => getScreenerIndustries(), `/market/screener/industries`],
  [
    'lists industries of an encoded sector',
    () => getScreenerIndustries('Health Care'),
    `/market/screener/industries?sector=Health%20Care`,
  ],
  ['reads the status', () => getScreenerStatus(), `/market/screener/status`],
  [
    'sets the threads',
    () => setScreenerThreads(4),
    `/market/screener/threads`,
    { method: 'PUT', body: JSON.stringify({ threads: 4 }) },
  ],
  ['starts a refresh', () => refreshScreener(), `/market/screener/refresh`, { method: 'POST' }],
  [
    'sets the refresh mode',
    () => setScreenerRefreshMode('weekly'),
    `/market/screener/refresh-mode`,
    { method: 'PUT', body: JSON.stringify({ mode: 'weekly' }) },
  ],
];

describe('screener API', () => {
  it.each(cases)('%s', async (_name, call, path, options) => {
    await call();
    expect(request).toHaveBeenCalledWith(...(options ? [path, options] : [path]));
  });
});
