import { beforeEach, describe, expect, it, vi } from 'vitest';
import config from '../../config/config.js';
import { apiUrl, request } from '../core/api.js';
import { addonFileUrl, listAddonUis } from './addons.js';

vi.mock('../core/api.js', () => ({
  request: vi.fn().mockResolvedValue({ items: [] }),
  apiUrl: vi.fn(/** @param {string} path */ (path) => `http://api${path}`),
}));

beforeEach(() => vi.clearAllMocks());

describe('addons', () => {
  it('lists the licensed add-on screens from the configured path', async () => {
    await expect(listAddonUis()).resolves.toEqual({ items: [] });
    expect(request).toHaveBeenCalledWith(config.addons.uiPath);
  });

  it('builds the address of an add-on file', () => {
    const url = addonFileUrl('charts', 'main.js');
    expect(apiUrl).toHaveBeenCalledWith(`${config.addons.uiPath}/charts/main.js`);
    expect(url).toBe(`http://api${config.addons.uiPath}/charts/main.js`);
  });
});
