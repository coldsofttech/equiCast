import { beforeEach, describe, expect, it, vi } from 'vitest';
import { listAddonUis } from '../../../api/addons/index.js';
import { loadAddon } from './loadAddons.js';

vi.mock('../../../api/addons/index.js', () => ({
  listAddonUis: vi.fn(),
  addonFileUrl: (name, path) => `/addons/${name}/${path}`,
}));

const found = { name: 'demo', script: 'index.js', style: 'index.css', slots: ['settings'] };
const module = { contract: 1, mount: () => ({}) };

beforeEach(() => vi.mocked(listAddonUis).mockResolvedValue({ items: [found] }));

describe('loadAddon', () => {
  it('imports the script and links the stylesheet', async () => {
    const load = vi.fn().mockResolvedValue(module);

    expect(await loadAddon('settings', load)).toBe(module);
    expect(load).toHaveBeenCalledWith('/addons/demo/index.js');
    expect(document.head.querySelector('link[href="/addons/demo/index.css"]')).not.toBeNull();
  });

  it('gives nothing for another slot or contract, or a broken script', async () => {
    expect(await loadAddon('holdings-heatmap', vi.fn())).toBeNull();
    expect(await loadAddon('settings', async () => ({ ...module, contract: 2 }))).toBeNull();
    expect(await loadAddon('settings', async () => Promise.reject(new Error('broken')))).toBeNull();
  });
});
