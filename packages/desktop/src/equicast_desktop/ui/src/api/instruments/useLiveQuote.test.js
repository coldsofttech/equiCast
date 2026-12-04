import { StrictMode, createElement } from 'react';
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, configure, renderHook } from '@testing-library/react';
import { getLiveQuote } from './instruments.js';
import config from '../../config/config.json';
import { useLiveQuote } from './useLiveQuote.js';

vi.mock('./instruments.js', () => ({ getLiveQuote: vi.fn() }));

const POLL_MS = config.polling.liveQuoteMs;

/** @param {{ children: import('react').ReactNode }} props */
const wrapper = ({ children }) => createElement(StrictMode, null, children);

/** @param {number} price */
const quote = (price) => ({
  price,
  change_percent: 0.01,
  currency: 'USD',
  updated: '2026-11-27T15:30:00Z',
});

/** Lets pending promises settle without moving the clock. */
const settle = () => act(() => vi.advanceTimersByTimeAsync(0));

// These tests count calls and timers, so they render once; the StrictMode wrapper below covers the
// double-run of effects.
beforeAll(() => configure({ reactStrictMode: false }));
afterAll(() => configure({ reactStrictMode: true }));

describe('useLiveQuote', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.mocked(getLiveQuote).mockReset();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('is empty until the price arrives', async () => {
    vi.mocked(getLiveQuote).mockResolvedValue(quote(91.88));
    const { result } = renderHook(() => useLiveQuote('AAPL', 5), { wrapper });
    expect(result.current).toBeNull();
    await settle();
    expect(result.current).toEqual(quote(91.88));
    expect(getLiveQuote).toHaveBeenCalledWith('AAPL', 5);
  });

  it('stays empty while the API has no price yet', async () => {
    vi.mocked(getLiveQuote).mockResolvedValue({ ...quote(0), price: null });
    const { result } = renderHook(() => useLiveQuote('AAPL', 5), { wrapper });
    await settle();
    expect(result.current).toBeNull();
  });

  it('reads the price again on every poll', async () => {
    vi.mocked(getLiveQuote).mockResolvedValueOnce(quote(91.88)).mockResolvedValue(quote(92.5));
    const { result } = renderHook(() => useLiveQuote('AAPL', 5));
    await settle();
    expect(result.current?.price).toBe(91.88);
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(getLiveQuote).toHaveBeenCalledTimes(2);
    expect(result.current?.price).toBe(92.5);
  });

  it('keeps the last price when a poll fails', async () => {
    vi.mocked(getLiveQuote)
      .mockResolvedValueOnce(quote(91.88))
      .mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useLiveQuote('AAPL', 5));
    await settle();
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(getLiveQuote).toHaveBeenCalledTimes(2);
    expect(result.current?.price).toBe(91.88);
  });

  it('shows nothing for a new symbol until its own price arrives', async () => {
    vi.mocked(getLiveQuote).mockResolvedValueOnce(quote(91.88));
    const { result, rerender } = renderHook(({ symbol }) => useLiveQuote(symbol, 5), {
      initialProps: { symbol: 'AAPL' },
    });
    await settle();
    expect(result.current?.price).toBe(91.88);

    vi.mocked(getLiveQuote).mockResolvedValueOnce(quote(310.2));
    rerender({ symbol: 'MSFT' });
    expect(result.current).toBeNull();
    await settle();
    expect(getLiveQuote).toHaveBeenLastCalledWith('MSFT', 5);
    expect(result.current?.price).toBe(310.2);
  });

  it('stops polling once it unmounts', async () => {
    vi.mocked(getLiveQuote).mockResolvedValue(quote(91.88));
    const { unmount } = renderHook(() => useLiveQuote('AAPL', 5));
    await settle();
    unmount();
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS * 3));
    expect(getLiveQuote).toHaveBeenCalledTimes(1);
  });
});
