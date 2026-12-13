import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import config from '../../config/config.json';
import {
  getCagr,
  getDividends,
  getEvents,
  getHistory,
  getInstrument,
  getIntraday,
  getLiveQuote,
  getMarketStatus,
  getNews,
  getPressure,
  getProfile,
  getStats,
  getTickerRequest,
  searchMarket,
} from './instruments.js';

vi.mock('../core/api.js', () => ({
  request: vi.fn().mockResolvedValue({ ok: true }),
  remember: vi.fn(/** @param {unknown} value */ (value) => value),
}));

beforeEach(() => vi.mocked(request).mockClear());

/** @type {[name: string, call: () => Promise<unknown>, path: string, options?: RequestInit][]} */
const cases = [
  ['gets the instrument', () => getInstrument('AAPL'), `/market/instruments/AAPL`],
  ['gets the CAGR', () => getCagr('AAPL'), `/market/instruments/AAPL/cagr`],
  ['gets the history', () => getHistory('AAPL'), `/market/instruments/AAPL/history`],
  [
    'gets intraday with the configured interval',
    () => getIntraday('AAPL'),
    `/market/instruments/AAPL/intraday?interval=${config.market.intradayInterval}`,
  ],
  [
    'gets intraday with a chosen interval',
    () => getIntraday('AAPL', '5m'),
    `/market/instruments/AAPL/intraday?interval=5m`,
  ],
  ['gets the stats', () => getStats('AAPL'), `/market/instruments/AAPL/stats`],
  ['gets the profile', () => getProfile('AAPL'), `/market/instruments/AAPL/profile`],
  [
    'gets the market status',
    () => getMarketStatus('AAPL'),
    `/market/instruments/AAPL/market-status`,
  ],
  [
    'gets the live quote',
    () => getLiveQuote('AAPL', 5),
    `/market/instruments/AAPL/live?refresh_minutes=5`,
  ],
  ['gets the pressure', () => getPressure('AAPL'), `/market/instruments/AAPL/pressure`],
  ['gets the news', () => getNews('AAPL', 7), `/market/instruments/AAPL/news?days=7`],
  ['gets the events', () => getEvents('AAPL'), `/market/instruments/AAPL/events`],
  [
    'gets dividends in an encoded currency',
    () => getDividends('AAPL', 'GBp'),
    `/market/instruments/AAPL/dividends?currency=GBp`,
  ],
  ['encodes the symbol', () => getInstrument('BRK/B'), `/market/instruments/BRK%2FB`],
  [
    'searches the market with an encoded query',
    () => searchMarket('a&b'),
    `/market/search?q=a%26b`,
  ],
  [
    'asks for a ticker without a type',
    () => getTickerRequest('XYZ'),
    `/market/ticker-request?q=XYZ`,
  ],
  [
    'asks for a ticker with a type',
    () => getTickerRequest('XYZ', 'ETF'),
    `/market/ticker-request?q=XYZ&type=ETF`,
  ],
];

describe('instruments API', () => {
  it.each(cases)('%s', async (_name, call, path, options) => {
    await call();
    expect(request).toHaveBeenCalledWith(...(options ? [path, options] : [path]));
  });
});
