import { beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import { resetCache, settingsOptions } from './settings.js';

vi.mock('../core/api.js', () => ({
  request: vi.fn().mockResolvedValue({ ok: true }),
  remember: vi.fn(/** @param {unknown} value */ (value) => value),
}));

beforeEach(() => vi.mocked(request).mockClear());

/** @type {[name: string, call: () => Promise<unknown>, path: string, options?: RequestInit][]} */
const cases = [
    ['reads the options', () => settingsOptions(), `/settings/options`],
    ['resets the market cache', () => resetCache(), `/market/cache`, { method: 'DELETE' }],
];

describe('settings API', () => {
  it.each(cases)('%s', async (_name, call, path, options) => {
    await call();
    expect(request).toHaveBeenCalledWith(...(options ? [path, options] : [path]));
  });
});
