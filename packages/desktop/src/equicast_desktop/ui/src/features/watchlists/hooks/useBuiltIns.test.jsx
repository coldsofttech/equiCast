import { act, renderHook, waitFor } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import * as api from '../../../api/watchlists/index.js';
import { useBuiltIns } from './useBuiltIns.js';

vi.mock('../../../api/watchlists/index.js');

it('reads the built-in lists', async () => {
  api.listBuiltInWatchlists.mockResolvedValue([{ key: 'holdings', item_count: 2 }]);
  const { result } = renderHook(() => useBuiltIns());
  await waitFor(() =>
    expect(result.current.builtIns).toEqual([{ key: 'holdings', item_count: 2 }]),
  );
});

it('fills in the missing counts, and takes the count of an open list', async () => {
  api.listBuiltInWatchlists.mockResolvedValue([{ key: 'winners', item_count: null, limit: 25 }]);
  api.getBuiltInCount.mockResolvedValue({ key: 'winners', item_count: 25, limit: 25 });
  const { result } = renderHook(() => useBuiltIns());
  await waitFor(() => expect(result.current.builtIns[0]?.item_count).toBe(25));
  act(() => result.current.setCount('winners', 3));
  expect(result.current.builtIns[0].item_count).toBe(3);
});
