import { beforeEach, describe, expect, it, vi } from 'vitest';
import config from '../../config/config.js';
import { request } from '../core/api.js';
import { getBenchmarkHistory, getBenchmarkStatus } from './benchmark.js';

vi.mock('../core/api.js', () => ({ request: vi.fn().mockResolvedValue({ available: true }) }));

beforeEach(() => vi.mocked(request).mockClear());

describe('benchmark', () => {
  it('asks whether index comparison is unlocked', async () => {
    await expect(getBenchmarkStatus()).resolves.toEqual({ available: true });
    expect(request).toHaveBeenCalledWith(config.benchmark.path);
  });

  it('fetches an index history', async () => {
    await getBenchmarkHistory('SPY');
    expect(request).toHaveBeenCalledWith(`${config.benchmark.path}/SPY/history`);
  });

  it('encodes the symbol in the path', async () => {
    await getBenchmarkHistory('^GSPC');
    expect(request).toHaveBeenCalledWith(`${config.benchmark.path}/%5EGSPC/history`);
  });
});
