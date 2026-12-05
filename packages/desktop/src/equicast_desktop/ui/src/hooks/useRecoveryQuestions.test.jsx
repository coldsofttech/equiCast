import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { recoveryQuestions } from '../api/auth/index.js';
import { useRecoveryQuestions } from './useRecoveryQuestions.js';

vi.mock('../api/auth/index.js', () => ({ recoveryQuestions: vi.fn() }));

describe('useRecoveryQuestions', () => {
  beforeEach(() => {
    vi.mocked(recoveryQuestions).mockReset();
  });

  it('loads the sets', async () => {
    vi.mocked(recoveryQuestions).mockResolvedValue({ sets: [['a'], ['b'], ['c']] });
    const { result } = renderHook(() => useRecoveryQuestions());
    await waitFor(() => expect(result.current.sets).toHaveLength(3));
    expect(result.current.error).toBe('');
  });

  it('reports a failure', async () => {
    vi.mocked(recoveryQuestions).mockRejectedValue(new Error('offline'));
    const { result } = renderHook(() => useRecoveryQuestions());
    await waitFor(() => expect(result.current.error).toBe('offline'));
  });

  it('ignores a late response after unmount', async () => {
    /** @type {(body: { sets: string[][] }) => void} */
    let resolve = () => {};
    vi.mocked(recoveryQuestions).mockReturnValue(
      new Promise((r) => {
        resolve = r;
      }),
    );
    const { result, unmount } = renderHook(() => useRecoveryQuestions());
    unmount();
    resolve({ sets: [['a']] });
    await Promise.resolve();
    expect(result.current.sets).toEqual([]);
  });
});
