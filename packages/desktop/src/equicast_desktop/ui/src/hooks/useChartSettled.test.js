import { describe, expect, it } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { useChartSettled } from './useChartSettled.js';

describe('useChartSettled', () => {
  it('starts unsettled and settles when the chart says so', () => {
    const { result } = renderHook(() => useChartSettled(1, 0));
    expect(result.current[0]).toBe(false);
    act(() => result.current[1]());
    expect(result.current[0]).toBe(true);
  });

  it('starts again for another account or load of the page', () => {
    const { result, rerender } = renderHook(({ id, version }) => useChartSettled(id, version), {
      initialProps: { id: 1, version: 0 },
    });
    act(() => result.current[1]());
    rerender({ id: 1, version: 1 });
    expect(result.current[0]).toBe(false);
    act(() => result.current[1]());
    rerender({ id: 2, version: 1 });
    expect(result.current[0]).toBe(false);
  });
});
