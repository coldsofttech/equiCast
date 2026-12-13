import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, render, screen } from '@testing-library/react';
import { useOutOfView } from './useOutOfView.js';

/** @type {((entries: { isIntersecting: boolean }[]) => void) | null} */
let report = null;
const observe = vi.fn();
const disconnect = vi.fn();

function Probe() {
  const [ref, out] = useOutOfView();
  return (
    <div>
      <p ref={ref}>Watched</p>
      <p>{out ? 'out of view' : 'in view'}</p>
    </div>
  );
}

describe('useOutOfView', () => {
  const original = globalThis.IntersectionObserver;

  beforeEach(() => {
    report = null;
    observe.mockClear();
    disconnect.mockClear();
    globalThis.IntersectionObserver = /** @type {any} */ (
      class {
        /** @param {(entries: { isIntersecting: boolean }[]) => void} callback */
        constructor(callback) {
          report = callback;
        }

        observe = observe;
        disconnect = disconnect;
      }
    );
  });

  afterEach(() => {
    globalThis.IntersectionObserver = original;
  });

  it('starts in view and watches the element', () => {
    render(<Probe />);
    expect(screen.getByText('in view')).toBeInTheDocument();
    expect(observe).toHaveBeenCalledWith(screen.getByText('Watched'));
  });

  it('follows the element leaving and returning', () => {
    render(<Probe />);
    act(() => report?.([{ isIntersecting: false }]));
    expect(screen.getByText('out of view')).toBeInTheDocument();
    act(() => report?.([{ isIntersecting: true }]));
    expect(screen.getByText('in view')).toBeInTheDocument();
  });

  it('stops watching on unmount', () => {
    const { unmount } = render(<Probe />);
    const before = disconnect.mock.calls.length;
    unmount();
    expect(disconnect.mock.calls.length).toBe(before + 1);
  });
});
