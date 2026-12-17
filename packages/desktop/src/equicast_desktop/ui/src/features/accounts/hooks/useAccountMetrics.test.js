import { afterAll, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { configure, renderHook, waitFor } from '@testing-library/react';
import { getAccountMetrics } from '../../../api/accounts/index.js';
import { useAccountMetrics } from './useAccountMetrics.js';

vi.mock('../../../api/accounts/index.js', () => ({ getAccountMetrics: vi.fn() }));

// These tests count calls, so they render once; StrictMode's double run of effects is covered
// by the other tests.
beforeAll(() => configure({ reactStrictMode: false }));
afterAll(() => configure({ reactStrictMode: true }));

beforeEach(() => vi.mocked(getAccountMetrics).mockReset());

describe('useAccountMetrics', () => {
  it('loads the account figures, and again when the version changes', async () => {
    vi.mocked(getAccountMetrics).mockResolvedValue(
      /** @type {any} */ ({ value: 10, unpriced_count: 0 }),
    );
    const { result, rerender } = renderHook(({ version }) => useAccountMetrics(4, version), {
      initialProps: { version: 0 },
    });
    await waitFor(() => expect(result.current.data).toMatchObject({ value: 10 }));
    expect(getAccountMetrics).toHaveBeenCalledWith(4);
    rerender({ version: 1 });
    await waitFor(() => expect(getAccountMetrics).toHaveBeenCalledTimes(2));
  });
});
