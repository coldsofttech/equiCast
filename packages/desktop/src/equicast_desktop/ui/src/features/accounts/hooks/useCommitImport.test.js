import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { commitImport } from '../../../api/accounts/index.js';
import { useCommitImport } from './useCommitImport.js';

vi.mock('../../../api/accounts/index.js', () => ({ commitImport: vi.fn() }));

beforeEach(() => {
  vi.mocked(commitImport).mockReset();
  vi.stubGlobal('crypto', { randomUUID: () => 'run-1' });
});

describe('useCommitImport', () => {
  it('shows a saving run while committing and returns the result', async () => {
    /** @type {(value: unknown) => void} */
    let finish = () => {};
    vi.mocked(commitImport).mockReturnValue(new Promise((resolve) => (finish = resolve)));
    const { result } = renderHook(() => useCommitImport('12', 'trades.csv'));
    expect(result.current.progressProps.run).toBeNull();

    /** @type {Promise<unknown>} */
    let done = Promise.resolve();
    act(() => {
      done = result.current.commit('imp', ['AAPL'], { A: 'B' }, { AAPL: 3 });
    });
    expect(result.current.progressProps.run).toEqual({
      id: 'run-1',
      fileName: 'trades.csv',
      entries: 12,
      saving: true,
    });
    expect(commitImport).toHaveBeenCalledWith('imp', ['AAPL'], { A: 'B' }, { AAPL: 3 }, 'run-1');

    await act(async () => {
      finish('saved');
      await done;
    });
    await expect(done).resolves.toBe('saved');
    expect(result.current.progressProps.run).toBeNull();
  });

  it('clears the run and rethrows when saving fails', async () => {
    vi.mocked(commitImport).mockRejectedValue(new Error('nope'));
    const { result } = renderHook(() => useCommitImport(undefined));
    await act(async () => {
      await expect(result.current.commit('imp', null, {}, {})).rejects.toThrow('nope');
    });
    expect(result.current.progressProps.run).toBeNull();
  });

  it('counts a missing entry total as zero and names the screen by default', () => {
    vi.mocked(commitImport).mockReturnValue(new Promise(() => {}));
    const { result } = renderHook(() => useCommitImport(undefined));
    act(() => {
      void result.current.commit('imp', null, {}, {});
    });
    expect(result.current.progressProps.run).toMatchObject({
      fileName: 'Saving your import',
      entries: 0,
    });
  });
});
