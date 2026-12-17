import { beforeEach, describe, expect, it, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { getPieInfo } from '../../../api/accounts/index.js';
import { usePieInfo } from './usePieInfo.js';

vi.mock('../../../api/accounts/index.js', () => ({ getPieInfo: vi.fn() }));

const found = { id: 9, name: 'Growth', description: '', icon: null, account_name: 'ISA' };

beforeEach(() => {
  vi.mocked(getPieInfo).mockReset();
});

describe('usePieInfo', () => {
  it('is null until the pie answers', async () => {
    vi.mocked(getPieInfo).mockResolvedValue(found);
    const { result } = renderHook(() => usePieInfo(4, 9));
    expect(result.current.info).toBeNull();
    await waitFor(() => expect(result.current.info).toEqual(found));
    expect(getPieInfo).toHaveBeenCalledWith(4, 9);
  });

  it('replaces what it holds when the pie is changed', async () => {
    vi.mocked(getPieInfo).mockResolvedValue(found);
    const { result } = renderHook(() => usePieInfo(4, 9));
    await waitFor(() => expect(result.current.info).not.toBeNull());
    result.current.setInfo({ ...found, name: 'Income' });
    await waitFor(() => expect(result.current.info?.name).toBe('Income'));
    expect(result.current.info?.account_name).toBe('ISA');
  });
});
