import { describe, expect, it, vi } from 'vitest';
import { fireEvent, renderHook } from '@testing-library/react';
import { useKeyDown } from './useKeyDown.js';

describe('useKeyDown', () => {
  it('calls the handler for the key', () => {
    const handler = vi.fn();
    renderHook(() => useKeyDown('Escape', handler));
    fireEvent.keyDown(document, { key: 'a' });
    expect(handler).not.toHaveBeenCalled();
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(handler).toHaveBeenCalledTimes(1);
  });

  it('accepts a predicate for shortcuts', () => {
    const handler = vi.fn();
    const ctrlK = (/** @type {KeyboardEvent} */ event) => event.ctrlKey && event.key === 'k';
    renderHook(() => useKeyDown(ctrlK, handler));
    fireEvent.keyDown(document, { key: 'k' });
    fireEvent.keyDown(document, { key: 'k', ctrlKey: true });
    expect(handler).toHaveBeenCalledTimes(1);
  });

  it('listens only while enabled and uses the latest handler', () => {
    const first = vi.fn();
    const second = vi.fn();
    const { rerender } = renderHook(({ fn, on }) => useKeyDown('Escape', fn, on), {
      initialProps: { fn: first, on: false },
    });
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(first).not.toHaveBeenCalled();
    rerender({ fn: second, on: true });
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(first).not.toHaveBeenCalled();
    expect(second).toHaveBeenCalledTimes(1);
  });
});
