import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { getInstruments } from '../../../api/instruments/index.js';
import { useInstrumentLookup } from './useInstrumentLookup.js';

vi.mock('../../../api/instruments/index.js', () => ({ getInstruments: vi.fn() }));

const found = {
  instruments: [{ symbol: 'AAPL', name: 'Apple', icon_url: 'a.png', quote_type: 'EQUITY' }],
};

beforeEach(() => {
  vi.mocked(getInstruments).mockReset();
});
afterEach(() => vi.useRealTimers());

/** @param {any} update */
const apply = (update) => update({});

describe('useInstrumentLookup', () => {
  it('looks up holdings that have no details and records them', async () => {
    vi.mocked(getInstruments).mockResolvedValue(/** @type {any} */ (found));
    const setInstruments = vi.fn();
    renderHook(() => useInstrumentLookup([{ symbol: 'AAPL' }], {}, setInstruments));
    await waitFor(() => expect(setInstruments).toHaveBeenCalled());
    expect(getInstruments).toHaveBeenCalledWith(['AAPL']);
    expect(apply(setInstruments.mock.calls[0][0])).toEqual({
      AAPL: { name: 'Apple', icon_url: 'a.png', instrument_type: 'EQUITY' },
    });
  });

  it('skips holdings that already have details', () => {
    const setInstruments = vi.fn();
    renderHook(() =>
      useInstrumentLookup(
        [{ symbol: 'AAPL' }],
        { AAPL: { name: 'Apple', icon_url: '', instrument_type: '' } },
        setInstruments,
      ),
    );
    expect(getInstruments).not.toHaveBeenCalled();
  });

  it('looks each symbol up once', async () => {
    vi.mocked(getInstruments).mockResolvedValue(/** @type {any} */ (found));
    const setInstruments = vi.fn();
    const holdings = [{ symbol: 'AAPL' }];
    const { rerender } = renderHook(() => useInstrumentLookup(holdings, {}, setInstruments));
    rerender();
    await waitFor(() => expect(setInstruments).toHaveBeenCalled());
    expect(getInstruments).toHaveBeenCalledTimes(1);
  });

  it('retries a failed lookup', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.mocked(getInstruments)
      .mockRejectedValueOnce(new Error('slow'))
      .mockResolvedValue(/** @type {any} */ (found));
    const setInstruments = vi.fn();
    renderHook(() => useInstrumentLookup([{ symbol: 'AAPL' }], {}, setInstruments));
    await vi.advanceTimersByTimeAsync(1600);
    await waitFor(() => expect(setInstruments).toHaveBeenCalled());
    expect(getInstruments).toHaveBeenCalledTimes(2);
  });

  it('gives up after three tries and allows another go later', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.mocked(getInstruments).mockRejectedValue(new Error('down'));
    const setInstruments = vi.fn();
    renderHook(() => useInstrumentLookup([{ symbol: 'AAPL' }], {}, setInstruments));
    await vi.advanceTimersByTimeAsync(3500);
    expect(getInstruments).toHaveBeenCalledTimes(3);
    expect(setInstruments).not.toHaveBeenCalled();
  });

  it('looks many holdings up in one call', async () => {
    vi.mocked(getInstruments).mockResolvedValue({ instruments: [] });
    const holdings = ['AAPL', 'MSFT', 'AMD'].map((symbol) => ({ symbol }));
    renderHook(() => useInstrumentLookup(holdings, {}, vi.fn()));
    await waitFor(() => expect(getInstruments).toHaveBeenCalled());
    expect(getInstruments).toHaveBeenCalledTimes(1);
    expect(getInstruments).toHaveBeenCalledWith(['AAPL', 'MSFT', 'AMD']);
  });
});
