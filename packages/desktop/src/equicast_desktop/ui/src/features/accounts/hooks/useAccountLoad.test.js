import { act, renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from '../../../api/accounts/index.js';
import { useAccountLoad } from './useAccountLoad.js';

vi.mock('../../../api/accounts/index.js', () => ({ getAccount: vi.fn() }));

const unpriced = { id: 7, unpriced_count: 1, holdings: [{ ticker: 'A', price: null }], pies: [] };
const priced = { id: 7, unpriced_count: 0, holdings: [{ ticker: 'A', price: 5 }], pies: [] };

/** A request that stays open until `resolve` is called. */
function deferred() {
  /** @type {(value: unknown) => void} */
  let resolve = () => {};
  const promise = new Promise((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

beforeEach(() => {
  vi.useFakeTimers();
  // A late tick after a test ends then waits quietly instead of calling an unmocked function.
  api.getAccount.mockReset().mockReturnValue(new Promise(() => {}));
});
afterEach(() => vi.useRealTimers());

const flush = () => act(async () => {});
const wait = (ms) => act(async () => vi.advanceTimersByTimeAsync(ms));

describe('useAccountLoad', () => {
  it('loads the account with its holdings and pies', async () => {
    api.getAccount.mockResolvedValue(priced);
    const { result } = renderHook(() => useAccountLoad(7, 1, 0, 5));
    expect(result.current.account).toBeNull();
    await flush();
    expect(result.current.account).toBe(priced);
    expect(result.current.holdings).toBe(priced.holdings);
  });

  it('asks again every few seconds while a price is unknown, and stops when all are in', async () => {
    api.getAccount.mockResolvedValueOnce(unpriced).mockResolvedValue(priced);
    renderHook(() => useAccountLoad(7, 1, 0, 5));
    await flush();
    await wait(3000);
    expect(api.getAccount).toHaveBeenCalledTimes(2);
    await wait(60_000);
    expect(api.getAccount).toHaveBeenCalledTimes(2);
  });

  it('does not start another request while one is still open, and applies its answer', async () => {
    const slow = deferred();
    api.getAccount.mockReturnValueOnce(slow.promise);
    const { result } = renderHook(() => useAccountLoad(7, 1, 0, 5));
    await wait(10_000);
    expect(api.getAccount).toHaveBeenCalledTimes(1);
    slow.resolve(unpriced);
    await flush();
    expect(result.current.account).toBe(unpriced);
  });

  it('loads again straight after an open request when the version goes up', async () => {
    const slow = deferred();
    api.getAccount.mockReturnValueOnce(slow.promise).mockResolvedValue(priced);
    const { result, rerender } = renderHook(({ version }) => useAccountLoad(7, 1, version, 5), {
      initialProps: { version: 0 },
    });
    rerender({ version: 1 });
    expect(api.getAccount).toHaveBeenCalledTimes(1);
    slow.resolve(unpriced);
    await flush();
    expect(api.getAccount).toHaveBeenCalledTimes(2);
    expect(result.current.account).toBe(priced);
  });

  it('reports a failed first load, but keeps what it has when a refresh fails', async () => {
    api.getAccount.mockRejectedValueOnce(new Error('Account not found'));
    const first = renderHook(() => useAccountLoad(7, 1, 0, 5));
    await flush();
    expect(first.result.current.loadError).toBe('Account not found');

    api.getAccount.mockResolvedValueOnce(unpriced).mockRejectedValue(new Error('down'));
    const second = renderHook(() => useAccountLoad(8, 1, 0, 5));
    await flush();
    await wait(3000);
    expect(second.result.current.loadError).toBe('');
    expect(second.result.current.account).toBe(unpriced);
  });

  it('starts blank for another account and ignores a late answer for the old one', async () => {
    const old = deferred();
    api.getAccount.mockReturnValueOnce(old.promise).mockResolvedValue({ ...priced, id: 8 });
    const { result, rerender } = renderHook(({ id }) => useAccountLoad(id, 1, 0, 5), {
      initialProps: { id: 7 },
    });
    rerender({ id: 8 });
    expect(result.current.account).toBeNull();
    old.resolve(priced);
    await flush();
    expect(api.getAccount).toHaveBeenLastCalledWith(8);
    expect(result.current.account.id).toBe(8);
  });

  it('lets the page change holdings it has added', async () => {
    api.getAccount.mockResolvedValue(priced);
    const { result } = renderHook(() => useAccountLoad(7, 1, 0, 5));
    await flush();
    act(() => result.current.setHoldings((current) => [...current, { ticker: 'B', price: 1 }]));
    expect(result.current.holdings.map((h) => h.ticker)).toEqual(['A', 'B']);
  });
});
