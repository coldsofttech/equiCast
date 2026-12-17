import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import {
  getLicense,
  onLicenseChange,
  removeLicense,
  requestLicense,
  setLicense,
} from './license.js';

vi.mock('../core/api.js', () => ({ request: vi.fn() }));

beforeEach(() => {
  vi.mocked(request).mockReset();
  vi.mocked(request).mockResolvedValue({ type: 'pro' });
});

describe('license', () => {
  it('reads the license', async () => {
    await expect(getLicense()).resolves.toEqual({ type: 'pro' });
    expect(request).toHaveBeenCalledWith('/license');
  });

  it('asks for a license of the given type', async () => {
    await requestLicense('trial');
    expect(request).toHaveBeenCalledWith('/license/request', {
      method: 'POST',
      body: JSON.stringify({ type: 'trial' }),
    });
  });

  describe('changes', () => {
    it('tells listeners the license a new key unlocks', async () => {
      const listener = vi.fn();
      const stop = onLicenseChange(listener);
      await expect(setLicense('KEY')).resolves.toEqual({ type: 'pro' });
      expect(request).toHaveBeenCalledWith('/license', {
        method: 'PUT',
        body: JSON.stringify({ key: 'KEY' }),
      });
      expect(listener).toHaveBeenCalledWith({ type: 'pro' });
      stop();
    });

    it('tells listeners when the key is removed', async () => {
      vi.mocked(request).mockResolvedValue({ type: null });
      const listener = vi.fn();
      const stop = onLicenseChange(listener);
      await removeLicense();
      expect(request).toHaveBeenCalledWith('/license', { method: 'DELETE' });
      expect(listener).toHaveBeenCalledWith({ type: null });
      stop();
    });

    it('stops telling a listener once it unsubscribes', async () => {
      const kept = vi.fn();
      const dropped = vi.fn();
      const stopKept = onLicenseChange(kept);
      onLicenseChange(dropped)();
      await setLicense('KEY');
      expect(kept).toHaveBeenCalledOnce();
      expect(dropped).not.toHaveBeenCalled();
      stopKept();
    });

    it('does not tell listeners when the call fails', async () => {
      vi.mocked(request).mockRejectedValue(new Error('bad key'));
      const listener = vi.fn();
      const stop = onLicenseChange(listener);
      await expect(setLicense('BAD')).rejects.toThrow('bad key');
      expect(listener).not.toHaveBeenCalled();
      stop();
    });
  });
});
