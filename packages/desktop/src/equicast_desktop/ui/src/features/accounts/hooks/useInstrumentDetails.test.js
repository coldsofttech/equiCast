import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { getInstruments, getStats } from '../../../api/instruments/instruments.js';
import { useInstrumentDetails } from './useInstrumentDetails.js';

vi.mock('../../../api/instruments/instruments.js', () => ({
  getInstruments: vi.fn(),
  getStats: vi.fn(),
}));

beforeEach(() => {
  vi.mocked(getInstruments).mockReset();
  vi.mocked(getStats).mockReset();
  vi.mocked(getInstruments).mockImplementation(
    async (tickers) =>
      /** @type {any} */ ({
        instruments: tickers.map((ticker) => ({
          symbol: ticker,
          name: `${ticker} Inc`,
          quote_type: 'EQUITY',
          icon_url: `${ticker}.png`,
        })),
      }),
  );
  vi.mocked(getStats).mockResolvedValue(/** @type {any} */ ({ currency: 'USD' }));
});

describe('useInstrumentDetails', () => {
  it('fills in name, type, icon and currency for each ticker', async () => {
    const { result } = renderHook(() => useInstrumentDetails(['AAPL', 'MSFT']));
    await waitFor(() => expect(Object.keys(result.current)).toHaveLength(2));
    await waitFor(() => expect(result.current.MSFT.currency).toBe('USD'));
    expect(result.current.AAPL).toEqual({
      name: 'AAPL Inc',
      type: 'EQUITY',
      icon: 'AAPL.png',
      currency: 'USD',
    });
  });

  it('looks each ticker up once, however often it is listed', async () => {
    // StrictMode runs the effect twice, so compare with a list that names the ticker once.
    const single = renderHook(() => useInstrumentDetails(['AAPL']));
    await waitFor(() => expect(single.result.current.AAPL?.currency).toBe('USD'));
    const expected = vi.mocked(getInstruments).mock.calls.length;
    single.unmount();
    vi.mocked(getInstruments).mockClear();
    const { result } = renderHook(() => useInstrumentDetails(['AAPL', 'AAPL']));
    await waitFor(() => expect(result.current.AAPL?.currency).toBe('USD'));
    expect(getInstruments).toHaveBeenCalledTimes(expected);
  });

  it('leaves out the currency when figures are not wanted', async () => {
    const { result } = renderHook(() => useInstrumentDetails(['AAPL'], { figures: false }));
    await waitFor(() => expect(result.current.AAPL?.name).toBe('AAPL Inc'));
    expect(getStats).not.toHaveBeenCalled();
    expect(result.current.AAPL.currency).toBe('');
  });

  it('keeps a ticker that cannot be found bare', async () => {
    vi.mocked(getInstruments).mockRejectedValue(new Error('unknown'));
    vi.mocked(getStats).mockRejectedValue(new Error('unknown'));
    const { result } = renderHook(() => useInstrumentDetails(['ZZZ']));
    await waitFor(() => expect(getInstruments).toHaveBeenCalled());
    expect(result.current.ZZZ ?? { name: '' }).toMatchObject({ name: '' });
  });

  it('looks several tickers up in one call', async () => {
    const { result } = renderHook(() => useInstrumentDetails(['AAPL', 'MSFT', 'AMD']));
    await waitFor(() => expect(result.current.AMD?.currency).toBe('USD'));
    // StrictMode runs the effect twice, but never one call a ticker.
    for (const [asked] of vi.mocked(getInstruments).mock.calls) {
      expect(asked).toEqual(['AAPL', 'AMD', 'MSFT']);
    }
  });

  it('does nothing without tickers', () => {
    renderHook(() => useInstrumentDetails([]));
    expect(getInstruments).not.toHaveBeenCalled();
  });
});
