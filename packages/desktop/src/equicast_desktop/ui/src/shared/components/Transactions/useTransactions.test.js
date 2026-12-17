import { afterEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { useTransactions } from './useTransactions.js';

afterEach(() => vi.unstubAllGlobals());

describe('useTransactions', () => {
  it('fetches the page again when the refresh key changes', async () => {
    const fetchMock = vi.fn(async () => ({
      ok: true,
      status: 200,
      json: async () => ({ total: 0, items: [] }),
    }));
    vi.stubGlobal('fetch', fetchMock);
    const { rerender } = renderHook(({ key }) => useTransactions(2, undefined, 1, key), {
      initialProps: { key: 'AAPL' },
    });
    // StrictMode runs the first effect twice, so count from whatever the first load took.
    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const first = fetchMock.mock.calls.length;
    rerender({ key: 'AAPL,NVDA' });
    await waitFor(() => expect(fetchMock.mock.calls.length).toBeGreaterThan(first));
  });
});
