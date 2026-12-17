import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import { getMarketSyncStatus, refreshMarketData, setMarketSyncThreads } from './market-sync.js';

vi.mock('../core/api.js', () => ({ request: vi.fn().mockResolvedValue({ ok: true }) }));

beforeEach(() => vi.mocked(request).mockClear());

describe('market sync api', () => {
  it('reads the status', async () => {
    await getMarketSyncStatus();
    expect(request).toHaveBeenCalledWith('/market/sync/status');
  });

  it('starts a run', async () => {
    await refreshMarketData();
    expect(request).toHaveBeenCalledWith('/market/sync/refresh', { method: 'POST' });
  });

  it('sets the threads', async () => {
    await setMarketSyncThreads(4);
    expect(request).toHaveBeenCalledWith('/market/sync/threads', {
      method: 'PUT',
      body: '{"threads":4}',
    });
  });
});
