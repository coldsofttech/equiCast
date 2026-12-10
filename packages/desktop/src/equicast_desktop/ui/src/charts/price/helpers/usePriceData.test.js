import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, configure, renderHook, waitFor } from '@testing-library/react';
import { getEvents, getHistory, getIntraday } from '../../../api/instruments/index.js';
import { useEvents, useHistory, useIntraday } from './usePriceData.js';

vi.mock('../../../api/instruments/index.js', () => ({
  getEvents: vi.fn(),
  getHistory: vi.fn(),
  getIntraday: vi.fn(),
}));

/** @param {number} close */
const history = (close) => ({
  dates: ['2024-01-02', '2024-01-03'],
  open: [close, close],
  high: [close, close],
  low: [close, close],
  close: [close, close + 1],
});

/** @param {number} close */
const intraday = (close) => ({
  times: ['2024-05-03T14:00:00Z'],
  open: [close],
  high: [close],
  low: [close],
  close: [close],
  session_start: '2024-05-03T13:30:00Z',
  session_end: '2024-05-03T20:00:00Z',
});

describe('useHistory', () => {
  beforeEach(() => {
    vi.mocked(getHistory).mockReset();
  });

  it('loads one bar per trading day', async () => {
    vi.mocked(getHistory).mockResolvedValue(history(10));
    const { result } = renderHook(() => useHistory('AAPL'));
    expect(result.current).toEqual({ bars: null, error: '' });
    await waitFor(() => expect(result.current.bars).toHaveLength(2));
    expect(getHistory).toHaveBeenCalledWith('AAPL');
    expect(result.current.bars?.[1].close).toBe(11);
    expect(result.current.error).toBe('');
  });

  it('loads nothing without a symbol', () => {
    const { result } = renderHook(() => useHistory(''));
    expect(result.current).toEqual({ bars: null, error: '' });
    expect(getHistory).not.toHaveBeenCalled();
  });

  it('reports a failed load', async () => {
    vi.mocked(getHistory).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useHistory('AAPL'));
    await waitFor(() => expect(result.current.error).toBe('offline'));
    expect(result.current.bars).toBeNull();
  });

  it('shows nothing for a new symbol until its own history arrives', async () => {
    vi.mocked(getHistory).mockImplementation(async (symbol) =>
      history(symbol === 'AAPL' ? 10 : 50),
    );
    const { result, rerender } = renderHook(({ symbol }) => useHistory(symbol), {
      initialProps: { symbol: 'AAPL' },
    });
    await waitFor(() => expect(result.current.bars).not.toBeNull());

    rerender({ symbol: 'MSFT' });
    expect(result.current.bars).toBeNull();
    await waitFor(() => expect(result.current.bars?.[0].close).toBe(50));
  });

  it('ignores a response that arrives after the symbol changed', async () => {
    /** @type {(value: ReturnType<typeof history>) => void} */
    let finishFirst = () => {};
    vi.mocked(getHistory).mockImplementation((symbol) =>
      symbol === 'AAPL'
        ? new Promise((resolve) => {
            finishFirst = resolve;
          })
        : Promise.resolve(history(50)),
    );
    const { result, rerender } = renderHook(({ symbol }) => useHistory(symbol), {
      initialProps: { symbol: 'AAPL' },
    });
    rerender({ symbol: 'MSFT' });
    await waitFor(() => expect(result.current.bars?.[0].close).toBe(50));
    await act(async () => finishFirst(history(10)));
    expect(result.current.bars?.[0].close).toBe(50);
  });
});

describe('useEvents', () => {
  beforeEach(() => {
    vi.mocked(getEvents).mockReset();
  });

  it('loads the events when enabled', async () => {
    vi.mocked(getEvents).mockResolvedValue({ events: [{ type: 'earnings' }] });
    const { result } = renderHook(() => useEvents('AAPL', true));
    expect(result.current.events).toBeNull();
    await waitFor(() => expect(result.current.events).toEqual([{ type: 'earnings' }]));
    expect(getEvents).toHaveBeenCalledWith('AAPL');
  });

  it('does not load while disabled or without a symbol', () => {
    const disabled = renderHook(() => useEvents('AAPL', false));
    const empty = renderHook(() => useEvents('', true));
    expect(disabled.result.current).toEqual({ events: null, error: '' });
    expect(empty.result.current).toEqual({ events: null, error: '' });
    expect(getEvents).not.toHaveBeenCalled();
  });

  it('settles on no events and an error when the load fails', async () => {
    vi.mocked(getEvents).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useEvents('AAPL', true));
    await waitFor(() => expect(result.current.error).toBe('offline'));
    expect(result.current.events).toEqual([]);
  });

  it('shows no events for a new symbol until its own arrive', async () => {
    vi.mocked(getEvents).mockImplementation(async (symbol) => ({
      events: [{ type: symbol === 'AAPL' ? 'a' : 'b' }],
    }));
    const { result, rerender } = renderHook(({ symbol }) => useEvents(symbol, true), {
      initialProps: { symbol: 'AAPL' },
    });
    await waitFor(() => expect(result.current.events).not.toBeNull());

    rerender({ symbol: 'MSFT' });
    expect(result.current.events).toBeNull();
    await waitFor(() => expect(result.current.events).toEqual([{ type: 'b' }]));
  });
});

describe('useIntraday', () => {
  // These tests count calls and timers, so they render once.
  beforeAll(() => configure({ reactStrictMode: false }));
  afterAll(() => configure({ reactStrictMode: true }));

  beforeEach(() => {
    vi.useFakeTimers();
    vi.mocked(getIntraday).mockReset();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  const settle = () => act(() => vi.advanceTimersByTimeAsync(0));

  it('loads the bars with the session bounds', async () => {
    vi.mocked(getIntraday).mockResolvedValue(intraday(10));
    const { result } = renderHook(() => useIntraday('AAPL', '5m', 5));
    expect(result.current).toBeNull();
    await settle();
    expect(getIntraday).toHaveBeenCalledWith('AAPL', '5m');
    expect(result.current?.bars).toHaveLength(1);
    expect(result.current?.session).toEqual({
      start: Date.parse('2024-05-03T13:30:00Z'),
      end: Date.parse('2024-05-03T20:00:00Z'),
    });
  });

  it('has no session when the API gives none', async () => {
    vi.mocked(getIntraday).mockResolvedValue({ ...intraday(10), session_start: null });
    const { result } = renderHook(() => useIntraday('AAPL', '1h', 5));
    await settle();
    expect(result.current?.session).toBeNull();
  });

  it('loads nothing without a symbol or an interval', async () => {
    renderHook(() => useIntraday('', '5m', 5));
    renderHook(() => useIntraday('AAPL', null, 5));
    await settle();
    expect(getIntraday).not.toHaveBeenCalled();
  });

  it('loads again every few minutes', async () => {
    vi.mocked(getIntraday).mockResolvedValueOnce(intraday(10)).mockResolvedValue(intraday(20));
    const { result } = renderHook(() => useIntraday('AAPL', '5m', 5));
    await settle();
    expect(result.current?.bars[0].close).toBe(10);
    await act(() => vi.advanceTimersByTimeAsync(5 * 60_000));
    expect(getIntraday).toHaveBeenCalledTimes(2);
    expect(result.current?.bars[0].close).toBe(20);
  });

  it('keeps the last bars when a refresh fails', async () => {
    vi.mocked(getIntraday)
      .mockResolvedValueOnce(intraday(10))
      .mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useIntraday('AAPL', '5m', 5));
    await settle();
    await act(() => vi.advanceTimersByTimeAsync(5 * 60_000));
    expect(result.current?.bars[0].close).toBe(10);
  });

  it('shows nothing for a new interval until its own bars arrive', async () => {
    vi.mocked(getIntraday).mockResolvedValueOnce(intraday(10));
    const { result, rerender } = renderHook(({ interval }) => useIntraday('AAPL', interval, 5), {
      initialProps: { interval: '5m' },
    });
    await settle();
    expect(result.current).not.toBeNull();

    vi.mocked(getIntraday).mockResolvedValueOnce(intraday(30));
    rerender({ interval: '1h' });
    expect(result.current).toBeNull();
    await settle();
    expect(result.current?.bars[0].close).toBe(30);
  });

  it('stops refreshing once it unmounts', async () => {
    vi.mocked(getIntraday).mockResolvedValue(intraday(10));
    const { unmount } = renderHook(() => useIntraday('AAPL', '5m', 5));
    await settle();
    unmount();
    await act(() => vi.advanceTimersByTimeAsync(5 * 60_000 * 3));
    expect(getIntraday).toHaveBeenCalledTimes(1);
  });
});
