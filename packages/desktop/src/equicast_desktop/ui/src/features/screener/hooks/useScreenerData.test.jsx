import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { getTickerRequest } from '../../../api/instruments/index.js';
import {
  getScreenerCategories,
  getScreenerExchanges,
  getScreenerFamilies,
  getScreenerIndustries,
  getScreenerSectors,
  screenMarket,
} from '../../../api/screener/index.js';
import { EMPTY_FILTERS, defaultSort } from '../helpers/screenerFilters.js';
import { useScreenerData } from './useScreenerData.js';

vi.mock('../../../api/instruments/index.js', () => ({ getTickerRequest: vi.fn() }));
vi.mock('../../../api/screener/index.js', () => ({
  getScreenerCategories: vi.fn(),
  getScreenerExchanges: vi.fn(),
  getScreenerFamilies: vi.fn(),
  getScreenerIndustries: vi.fn(),
  getScreenerSectors: vi.fn(),
  screenMarket: vi.fn(),
}));

// The hook waits out the debounce before asking, so give each wait room for it.
const SETTLE = { timeout: 3000 };

/** @param {Record<string, string>} [filters] */
function props(filters = {}) {
  const merged = { ...EMPTY_FILTERS, ...filters };
  return { filters: merged, sort: defaultSort(merged.type), page: 0, status: null };
}

describe('useScreenerData', () => {
  beforeEach(() => {
    vi.mocked(getTickerRequest).mockReset();
    vi.mocked(getScreenerExchanges).mockReset().mockResolvedValue([]);
    vi.mocked(getScreenerIndustries).mockReset().mockResolvedValue([]);
    vi.mocked(getScreenerSectors).mockReset().mockResolvedValue([]);
    vi.mocked(getScreenerFamilies).mockReset().mockResolvedValue([]);
    vi.mocked(getScreenerCategories).mockReset().mockResolvedValue([]);
    vi.mocked(screenMarket)
      .mockReset()
      .mockResolvedValue(/** @type {any} */ ({ rows: [], total: 0 }));
  });

  it('is busy until the page for the filters arrives, then lists it', async () => {
    vi.mocked(screenMarket).mockResolvedValue(
      /** @type {any} */ ({ rows: [{ symbol: 'AAPL' }], total: 1 }),
    );
    const { result } = renderHook(() => useScreenerData(props()));
    expect(result.current.busy).toBe(true);
    await waitFor(() => expect(result.current.busy).toBe(false), SETTLE);
    expect(result.current.rows).toEqual([{ symbol: 'AAPL' }]);
    expect(result.current.total).toBe(1);
    expect(result.current.error).toBe('');
  });

  it('asks for the filters, sort and page it was given', async () => {
    const { result } = renderHook(() => useScreenerData(props({ type: 'ETF', text: 'vanguard' })));
    await waitFor(() => expect(result.current.busy).toBe(false), SETTLE);
    const query = vi.mocked(screenMarket).mock.calls[0][0];
    expect(query.get('type')).toBe('ETF');
    expect(query.get('q')).toBe('vanguard');
    expect(query.get('offset')).toBe('0');
  });

  it('asks for only the securities in scope when told to', async () => {
    const { result } = renderHook(() => useScreenerData({ ...props(), inScopeOnly: true }));
    await waitFor(() => expect(result.current.busy).toBe(false), SETTLE);
    expect(vi.mocked(screenMarket).mock.calls[0][0].get('in_scope')).toBe('true');
  });

  it('reports a failed request', async () => {
    vi.mocked(screenMarket).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useScreenerData(props()));
    await waitFor(() => expect(result.current.error).toBe('offline'), SETTLE);
    expect(result.current.rows).toEqual([]);
    expect(result.current.busy).toBe(false);
  });

  it('offers a ticker request when a name or ticker matches nothing', async () => {
    vi.mocked(getTickerRequest).mockResolvedValue(
      /** @type {any} */ ({ url: 'https://example.test/request' }),
    );
    const { result } = renderHook(() => useScreenerData(props({ text: 'zzzz' })));
    await waitFor(
      () => expect(result.current.requestUrl).toBe('https://example.test/request'),
      SETTLE,
    );
    expect(getTickerRequest).toHaveBeenCalledWith('zzzz', 'EQUITY');
  });

  it('does not offer a ticker request when nothing was typed', async () => {
    const { result } = renderHook(() => useScreenerData(props()));
    await waitFor(() => expect(result.current.busy).toBe(false), SETTLE);
    expect(getTickerRequest).not.toHaveBeenCalled();
    expect(result.current.requestUrl).toBe('');
  });

  it('falls back to no link when the ticker request fails', async () => {
    vi.mocked(getTickerRequest).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useScreenerData(props({ text: 'zzzz' })));
    await waitFor(() => expect(result.current.busy).toBe(false), SETTLE);
    expect(result.current.requestUrl).toBe('');
    expect(result.current.error).toBe('');
  });

  it('loads exchanges, sectors and industries for stocks', async () => {
    vi.mocked(getScreenerExchanges).mockResolvedValue(/** @type {any} */ (['NMS']));
    vi.mocked(getScreenerSectors).mockResolvedValue(/** @type {any} */ (['Technology']));
    vi.mocked(getScreenerIndustries).mockResolvedValue(/** @type {any} */ (['Software']));
    const { result } = renderHook(() => useScreenerData(props({ region: 'us' })));
    await waitFor(() => expect(result.current.exchanges).toEqual(['NMS']));
    await waitFor(() => expect(result.current.sectors).toEqual(['Technology']));
    await waitFor(() => expect(result.current.industries).toEqual(['Software']));
    expect(getScreenerExchanges).toHaveBeenCalledWith('EQUITY', 'us');
  });

  it('leaves out the choices a type has no filters for', async () => {
    const { result } = renderHook(() => useScreenerData(props({ type: 'CURRENCY' })));
    await waitFor(() => expect(result.current.busy).toBe(false), SETTLE);
    expect(getScreenerExchanges).not.toHaveBeenCalled();
    expect(getScreenerSectors).not.toHaveBeenCalled();
    expect(getScreenerIndustries).not.toHaveBeenCalled();
  });

  it('drops industries that belong to another sector', async () => {
    vi.mocked(getScreenerIndustries).mockResolvedValue(/** @type {any} */ (['Software']));
    const { result, rerender } = renderHook((p) => useScreenerData(p), {
      initialProps: props({ sector: 'Technology' }),
    });
    await waitFor(() => expect(result.current.industries).toEqual(['Software']));
    vi.mocked(getScreenerIndustries).mockReturnValue(new Promise(() => {}));
    rerender(props({ sector: 'Energy' }));
    expect(result.current.industries).toEqual([]);
  });

  it('keeps going when the choices cannot be loaded', async () => {
    vi.mocked(getScreenerExchanges).mockRejectedValue(new Error('offline'));
    vi.mocked(getScreenerSectors).mockRejectedValue(new Error('offline'));
    vi.mocked(getScreenerIndustries).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useScreenerData(props()));
    await waitFor(() => expect(result.current.busy).toBe(false), SETTLE);
    expect(result.current.exchanges).toEqual([]);
    expect(result.current.sectors).toEqual([]);
    expect(result.current.industries).toEqual([]);
  });

  it('asks again when a refresh brings new figures', async () => {
    const { result, rerender } = renderHook((p) => useScreenerData(p), {
      initialProps: { ...props(), status: { state: 'idle', last_completed: 'a' } },
    });
    await waitFor(() => expect(result.current.busy).toBe(false), SETTLE);
    expect(screenMarket).toHaveBeenCalledTimes(1);
    rerender({ ...props(), status: { state: 'idle', last_completed: 'b' } });
    await waitFor(() => expect(screenMarket).toHaveBeenCalledTimes(2), SETTLE);
  });

  it('ignores a late response after unmount', async () => {
    /** @type {(body: any) => void} */
    let resolve = () => {};
    vi.mocked(screenMarket).mockReturnValue(
      new Promise((r) => {
        resolve = r;
      }),
    );
    const { result, unmount } = renderHook(() => useScreenerData(props()));
    await waitFor(() => expect(screenMarket).toHaveBeenCalled(), SETTLE);
    unmount();
    resolve({ rows: [{ symbol: 'AAPL' }], total: 1 });
    await Promise.resolve();
    expect(result.current.rows).toEqual([]);
  });
});
