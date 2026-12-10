import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { getLogLevel } from '../api/logs/index.js';
import { installGlobalHandlers, logger } from './logger.js';

function sent() {
  return vi
    .mocked(fetch)
    .mock.calls.filter(([path]) => path === '/api/v1/logs')
    .map(([, options]) => JSON.parse(String(options?.body)));
}

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(null, { status: 204 })),
  );
});
afterEach(() => vi.unstubAllGlobals());

describe('logger', () => {
  it('sends errors and warnings, but not info', () => {
    logger.error('boom one', { source: 'test' });
    logger.warn('careful one');
    logger.info('quiet one');
    expect(sent().map((entry) => [entry.level, entry.message])).toEqual([
      ['ERROR', 'boom one'],
      ['WARNING', 'careful one'],
    ]);
  });

  it('does not repeat the same message within seconds', () => {
    logger.error('same twice');
    logger.error('same twice');
    expect(sent()).toHaveLength(1);
  });

  it('does not throw when the API is down', async () => {
    vi.mocked(fetch).mockRejectedValue(new Error('down'));
    expect(() => logger.error('nobody home')).not.toThrow();
    await Promise.resolve();
  });

  it('logs a failed API call with its endpoint and status only', async () => {
    installGlobalHandlers();
    vi.mocked(fetch).mockImplementation(async (path) =>
      path === '/api/v1/logs'
        ? new Response(null, { status: 204 })
        : Response.json({ detail: 'secret detail' }, { status: 500 }),
    );
    await getLogLevel().catch(() => {});
    const entry = sent().find((item) => item.message.includes('/api/v1/logs/level'));
    expect(entry.message).toBe('API call failed: GET /api/v1/logs/level -> 500');
    expect(JSON.stringify(entry)).not.toContain('secret detail');
  });

  it('logs an uncaught error', () => {
    installGlobalHandlers();
    window.dispatchEvent(
      new ErrorEvent('error', { message: 'bad thing', error: new Error('bad') }),
    );
    expect(sent().some((entry) => entry.message === 'bad thing')).toBe(true);
  });
});
