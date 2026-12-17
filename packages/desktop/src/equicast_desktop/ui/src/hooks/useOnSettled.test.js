import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest';
import { configure, renderHook } from '@testing-library/react';
import { useOnSettled } from './useOnSettled.js';

const loading = { bars: null, error: '' };

// These tests count calls, so they render once; StrictMode's double run of effects is covered
// by the other tests.
beforeAll(() => configure({ reactStrictMode: false }));
afterAll(() => configure({ reactStrictMode: true }));

describe('useOnSettled', () => {
  it('waits while the history has not arrived', () => {
    const onSettled = vi.fn();
    renderHook(() => useOnSettled(loading, onSettled));
    expect(onSettled).not.toHaveBeenCalled();
  });

  it('is called once the history has arrived, even while prices are missing', () => {
    const onSettled = vi.fn();
    renderHook(() => useOnSettled({ bars: [], error: '' }, onSettled));
    expect(onSettled).toHaveBeenCalledTimes(1);
  });

  it('is called when loading failed, so nothing waits forever', () => {
    const onSettled = vi.fn();
    renderHook(() => useOnSettled({ ...loading, error: 'boom' }, onSettled));
    expect(onSettled).toHaveBeenCalledTimes(1);
  });

  it('copes with no callback', () => {
    expect(() => renderHook(() => useOnSettled({ bars: [], error: '' }, undefined))).not.toThrow();
  });
});
