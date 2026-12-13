import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import config from '../../config/config.json';
import { apiUrl, onRequestFailed, remember, request } from './api.js';

/** @param {number} status @param {unknown} body */
const reply = (status, body) => ({
  status,
  ok: status >= 200 && status < 300,
  json: () => Promise.resolve(body),
});

describe('apiUrl', () => {
  it('puts a path under the versioned base path', () => {
    expect(apiUrl('/market/news')).toBe(`${config.api.basePath}/users/me/market/news`);
  });

  it.each(config.api.unversionedPrefixes.map((prefix) => `${prefix}x`))(
    'leaves %s as it is',
    (path) => {
      expect(apiUrl(path)).toBe(path);
    },
  );
});

describe('request', () => {
  const fetchMock = vi.fn();
  const failed = vi.fn();

  beforeEach(() => {
    fetchMock.mockReset();
    failed.mockReset();
    vi.stubGlobal('fetch', fetchMock);
    onRequestFailed(failed);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    onRequestFailed(null);
  });

  it('sends JSON to the versioned address and returns the body', async () => {
    fetchMock.mockResolvedValue(reply(200, { a: 1 }));
    await expect(request('/x', { method: 'POST', body: '{}' })).resolves.toEqual({ a: 1 });
    const [url, options] = fetchMock.mock.calls[0];
    expect(url).toBe(`${config.api.basePath}/x`);
    expect(options.method).toBe('POST');
    expect(options.headers['Content-Type']).toBe('application/json');
  });

  it.each([202, 204])('resolves to null for %i without reading a body', async (status) => {
    fetchMock.mockResolvedValue({
      status,
      ok: true,
      json: () => Promise.reject(new Error('no body')),
    });
    await expect(request('/x')).resolves.toBeNull();
  });

  it('throws the detail of a failed call and reports only its method, endpoint and status', async () => {
    fetchMock.mockResolvedValue(reply(400, { detail: 'bad password', password: 'secret' }));
    await expect(request('/x?token=1', { method: 'PUT' })).rejects.toThrow('bad password');
    expect(failed).toHaveBeenCalledWith({
      method: 'PUT',
      endpoint: `${config.api.basePath}/x`,
      status: 400,
    });
  });

  it.each([
    [{ error: 'nope' }, 'nope'],
    [{}, 'Request failed (500)'],
  ])('falls back to the error or the status for %j', async (body, message) => {
    fetchMock.mockResolvedValue(reply(500, body));
    await expect(request('/x')).rejects.toThrow(message);
  });

  it('reports a network failure with status 0 and rethrows it', async () => {
    const error = new Error('offline');
    fetchMock.mockRejectedValue(error);
    await expect(request('/x')).rejects.toBe(error);
    expect(failed).toHaveBeenCalledWith({
      method: 'GET',
      endpoint: `${config.api.basePath}/x`,
      status: 0,
    });
  });

  it('sends the market provider of a remembered user in the configured header', async () => {
    fetchMock.mockResolvedValue(reply(200, {}));
    const user = { market_provider: 'yahoo' };
    expect(remember(user)).toBe(user);
    await request('/x');
    expect(fetchMock.mock.calls[0][1].headers[config.api.marketProviderHeader]).toBe('yahoo');
  });

  it('keeps the provider when a later user has none', async () => {
    fetchMock.mockResolvedValue(reply(200, {}));
    remember({ market_provider: 'yahoo' });
    remember({});
    await request('/x');
    expect(fetchMock.mock.calls[0][1].headers[config.api.marketProviderHeader]).toBe('yahoo');
  });
});
