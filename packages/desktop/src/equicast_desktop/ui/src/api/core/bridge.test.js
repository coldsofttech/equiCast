import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from './api.js';
import { appInfo } from './bridge.js';

vi.mock('./api.js', () => ({ request: vi.fn() }));

describe('appInfo', () => {
  beforeEach(() => vi.mocked(request).mockReset());

  it('calls the native action and returns its result', async () => {
    vi.mocked(request).mockResolvedValue({ available: true, result: { name: 'equiCast' } });
    await expect(appInfo()).resolves.toEqual({ name: 'equiCast' });
    expect(request).toHaveBeenCalledWith('/api/bridge/app_info', { method: 'POST', body: '{}' });
  });

  it('throws the reason when the action is not available', async () => {
    vi.mocked(request).mockResolvedValue({ available: false, reason: 'Browser only' });
    await expect(appInfo()).rejects.toThrow('Browser only');
  });

  it('throws a default message when no reason is given', async () => {
    vi.mocked(request).mockResolvedValue({ available: false });
    await expect(appInfo()).rejects.toThrow('Not available here');
  });
});
