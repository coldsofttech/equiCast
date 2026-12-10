import { StrictMode, createElement } from 'react';
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, configure, renderHook } from '@testing-library/react';
import {
  getScreenerStatus,
  refreshScreener,
  setScreenerRefreshMode,
  setScreenerThreads,
} from './screener.js';
import config from '../../config/config.json';
import { useScreenerStatus } from './useScreenerStatus.js';

vi.mock('./screener.js', () => ({
  getScreenerStatus: vi.fn(),
  refreshScreener: vi.fn(),
  setScreenerRefreshMode: vi.fn(),
  setScreenerThreads: vi.fn(),
}));

const POLL_MS = config.polling.screenerStatusMs;

/** @param {{ children: import('react').ReactNode }} props */
const wrapper = ({ children }) => createElement(StrictMode, null, children);

const idle = { state: 'idle' };
const running = { state: 'running' };

/** @typedef {ReturnType<typeof useScreenerStatus>} ScreenerStatusHook */

/** @typedef {(choice: never) => Promise<unknown>} Choice */

/** @type {[string, Choice, string | number, (hook: ScreenerStatusHook) => (choice: never) => Promise<boolean>][]} */
const choices = [
  ['chooseMode', setScreenerRefreshMode, 'weekly', (hook) => hook.chooseMode],
  ['chooseThreads', setScreenerThreads, 4, (hook) => hook.chooseThreads],
];

/** Lets pending promises settle without moving the clock. */
const settle = () => act(() => vi.advanceTimersByTimeAsync(0));

// These tests count calls and timers, so they render once; the StrictMode wrapper below covers the
// double-run of effects.
beforeAll(() => configure({ reactStrictMode: false }));
afterAll(() => configure({ reactStrictMode: true }));

describe('useScreenerStatus', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.mocked(getScreenerStatus).mockReset().mockResolvedValue(idle);
    vi.mocked(refreshScreener).mockReset().mockResolvedValue(undefined);
    vi.mocked(setScreenerRefreshMode).mockReset().mockResolvedValue(undefined);
    vi.mocked(setScreenerThreads).mockReset().mockResolvedValue(undefined);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('has no status until it has loaded', async () => {
    const { result } = renderHook(() => useScreenerStatus(), { wrapper });
    expect(result.current.status).toBeNull();
    expect(result.current.error).toBe('');
    await settle();
    expect(result.current.status).toEqual(idle);
  });

  it('shows why the status could not be loaded', async () => {
    vi.mocked(getScreenerStatus).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useScreenerStatus(), { wrapper });
    await settle();
    expect(result.current.status).toBeNull();
    expect(result.current.error).toBe('offline');
  });

  it('does not poll while nothing is refreshing', async () => {
    renderHook(() => useScreenerStatus());
    await settle();
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS * 3));
    expect(getScreenerStatus).toHaveBeenCalledTimes(1);
  });

  it('polls while a refresh is running and stops once it is done', async () => {
    vi.mocked(getScreenerStatus).mockResolvedValue(running);
    const { result } = renderHook(() => useScreenerStatus());
    await settle();
    expect(result.current.status).toEqual(running);

    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(getScreenerStatus).toHaveBeenCalledTimes(2);

    vi.mocked(getScreenerStatus).mockResolvedValue(idle);
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
    expect(result.current.status).toEqual(idle);

    const calls = vi.mocked(getScreenerStatus).mock.calls.length;
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS * 3));
    expect(getScreenerStatus).toHaveBeenCalledTimes(calls);
  });

  it('stops polling once it unmounts', async () => {
    vi.mocked(getScreenerStatus).mockResolvedValue(running);
    const { unmount } = renderHook(() => useScreenerStatus());
    await settle();
    unmount();
    await act(() => vi.advanceTimersByTimeAsync(POLL_MS * 3));
    expect(getScreenerStatus).toHaveBeenCalledTimes(1);
  });

  it('reads the status again on request', async () => {
    const { result } = renderHook(() => useScreenerStatus());
    await settle();
    vi.mocked(getScreenerStatus).mockResolvedValue(running);

    await act(() => result.current.reload());

    expect(result.current.status).toEqual(running);
  });

  it('starts a refresh and reads the status again', async () => {
    const { result } = renderHook(() => useScreenerStatus());
    await settle();
    vi.mocked(getScreenerStatus).mockResolvedValue(running);
    await act(() => result.current.refresh());
    expect(refreshScreener).toHaveBeenCalledTimes(1);
    expect(result.current.status).toEqual(running);
    expect(result.current.error).toBe('');
  });

  it('shows why a refresh could not start', async () => {
    vi.mocked(refreshScreener).mockRejectedValue(new Error('already running'));
    const { result } = renderHook(() => useScreenerStatus());
    await settle();
    await act(() => result.current.refresh());
    expect(result.current.error).toBe('already running');
  });

  it.each(choices)('%s saves the choice and resolves true', async (_name, api, value, pick) => {
    const { result } = renderHook(() => useScreenerStatus());
    await settle();
    /** @type {boolean | undefined} */
    let saved;
    await act(async () => {
      saved = await pick(result.current)(/** @type {never} */ (value));
    });
    expect(api).toHaveBeenCalledWith(value);
    expect(saved).toBe(true);
    expect(result.current.error).toBe('');
  });

  it.each(choices)(
    '%s shows the error and resolves false when it cannot save',
    async (_name, api, value, pick) => {
      vi.mocked(api).mockRejectedValue(new Error('rejected'));
      const { result } = renderHook(() => useScreenerStatus());
      await settle();
      /** @type {boolean | undefined} */
      let saved;
      await act(async () => {
        saved = await pick(result.current)(/** @type {never} */ (value));
      });
      expect(saved).toBe(false);
      expect(result.current.error).toBe('rejected');
    },
  );
});
