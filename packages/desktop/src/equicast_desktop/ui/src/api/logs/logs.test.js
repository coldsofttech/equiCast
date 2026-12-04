import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { request } from '../core/api.js';
import { deleteLogs, getLogLevel, postLog, setLogLevel } from './logs.js';

vi.mock('../core/api.js', () => ({
  request: vi.fn().mockResolvedValue({ ok: true }),
  apiUrl: (/** @type {string} */ path) => `/api/v1${path}`,
}));

beforeEach(() => vi.mocked(request).mockClear());
afterEach(() => vi.unstubAllGlobals());

/** @type {[name: string, call: () => Promise<unknown>, path: string, options?: RequestInit][]} */
const cases = [
    ['reads the level', () => getLogLevel(), '/logs/level'],
    [
      'sets the level',
      () => setLogLevel('DEBUG'),
      '/logs/level',
      { method: 'PUT', body: JSON.stringify({ level: 'DEBUG' }) },
    ],
    ['deletes the logs', () => deleteLogs(), '/logs', { method: 'DELETE' }],
];

describe('logs API', () => {
  it.each(cases)('%s', async (_name, call, path, options) => {
    await call();
    expect(request).toHaveBeenCalledWith(...(options ? [path, options] : [path]));
  });

  it('posts an entry straight to fetch so a failing log call cannot report itself', async () => {
    const fetchMock = vi.fn().mockResolvedValue({});
    vi.stubGlobal('fetch', fetchMock);
    const entry = { level: 'error', message: 'boom' };
    await postLog(entry);
    expect(fetchMock).toHaveBeenCalledWith('/api/v1/logs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(entry),
    });
    expect(request).not.toHaveBeenCalled();
  });
});
