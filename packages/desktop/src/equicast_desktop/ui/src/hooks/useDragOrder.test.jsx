import { act, renderHook } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { useDragOrder } from './useDragOrder.js';

const items = ['A', 'B', 'C'];
const keyOf = (item) => item;
const drag = { preventDefault: () => {}, currentTarget: document.createElement('button') };

const open = (save, onError = vi.fn()) =>
  renderHook(() => useDragOrder(items, keyOf, save, onError));

it('moves a dragged item to where it is dropped, and saves the order', async () => {
  const save = vi.fn().mockResolvedValue(null);
  const { result } = open(save);
  act(() => result.current.handleProps('A').onDragStart(drag));
  await act(async () => result.current.rowProps('C').onDrop(drag));
  expect(result.current.ordered).toEqual(['B', 'C', 'A']);
  expect(save).toHaveBeenCalledWith(['B', 'C', 'A']);
  expect(result.current.announcement).toBe('A moved to position 3 of 3');
});

it('steps one place, and not past either end', async () => {
  const save = vi.fn().mockResolvedValue(null);
  const { result } = open(save);
  await act(async () => result.current.handleProps('A').onStep(-1, drag.currentTarget));
  expect(save).not.toHaveBeenCalled();
  await act(async () => result.current.handleProps('B').onStep(-1, drag.currentTarget));
  expect(result.current.ordered).toEqual(['B', 'A', 'C']);
});

it('puts the order back when it cannot be saved', async () => {
  const onError = vi.fn();
  const { result } = open(vi.fn().mockRejectedValue(new Error('Offline')), onError);
  await act(async () => result.current.handleProps('C').onStep(-1, drag.currentTarget));
  expect(result.current.ordered).toEqual(['A', 'B', 'C']);
  expect(onError).toHaveBeenCalledWith('Offline');
});
