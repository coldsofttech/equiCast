import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { useImportProgress } from './useImportProgress.js';

const api = vi.hoisted(() => ({ importProgress: vi.fn() }));
vi.mock('../api/accounts/index.js', () => api);

describe('useImportProgress', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('asks nothing while no preview is running', () => {
    const { result } = renderHook(() => useImportProgress(null));

    expect(result.current.stage).toBe('reading');
    expect(api.importProgress).not.toHaveBeenCalled();
  });

  it('works out the time left from the speed so far', async () => {
    let done = 0;
    api.importProgress.mockImplementation(async () => ({
      stage: 'tickers',
      done: (done += 1),
      total: 10,
    }));
    const { result, unmount } = renderHook(() => useImportProgress('run-1'));

    await waitFor(() => expect(result.current.secondsLeft).toBeGreaterThan(0), { timeout: 3000 });
    unmount();
  });
});
