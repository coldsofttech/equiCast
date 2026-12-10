import { renderHook } from '@testing-library/react';
import { expect, it } from 'vitest';
import { useAnchored } from './useAnchored.js';

const at = (rect) => ({ current: { getBoundingClientRect: () => rect } });
const panel = (height) => {
  const node = document.createElement('div');
  Object.defineProperties(node, { offsetWidth: { value: 200 }, offsetHeight: { value: height } });
  return { current: node };
};

it('opens under the button, and above it near the bottom of the window', () => {
  const under = panel(100);
  renderHook(() => useAnchored(true, at({ left: 20, top: 40, bottom: 60 }), under));
  expect([under.current.style.left, under.current.style.top]).toEqual(['20px', '66px']);

  const over = panel(300);
  const bottom = window.innerHeight - 20;
  renderHook(() => useAnchored(true, at({ left: 5000, top: bottom - 20, bottom }), over));
  expect(over.current.style.top).toBe(`${bottom - 20 - 6 - 300}px`);
  expect(over.current.style.left).toBe(`${window.innerWidth - 200 - 8}px`);
});
