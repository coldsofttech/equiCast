import { act, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { useInView } from './useInView.js';

/** @type {Array<{ callback: Function, options: object, disconnected: boolean }>} */
let observers = [];

beforeEach(() => {
  observers = [];
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      constructor(callback, options) {
        this.entry = { callback, options, disconnected: false };
        observers.push(this.entry);
      }
      observe() {}
      disconnect() {
        this.entry.disconnected = true;
      }
    },
  );
});
afterEach(() => vi.unstubAllGlobals());

/** @param {{ margin?: string }} props */
function Probe({ margin }) {
  const [ref, seen] = useInView(margin);
  return (
    <div ref={ref} data-testid="probe">
      {seen ? 'seen' : 'waiting'}
    </div>
  );
}

describe('useInView', () => {
  it('waits until the element is near the viewport, then stays true', () => {
    render(<Probe />);
    expect(screen.getByText('waiting')).toBeInTheDocument();
    act(() => observers.at(-1).callback([{ isIntersecting: false }]));
    expect(screen.getByText('waiting')).toBeInTheDocument();
    act(() => observers.at(-1).callback([{ isIntersecting: true }]));
    expect(screen.getByText('seen')).toBeInTheDocument();
    expect(observers.at(-1).disconnected).toBe(true);
  });

  it('uses the margin it is given', () => {
    render(<Probe margin="50px" />);
    expect(observers.at(-1).options).toEqual({ rootMargin: '50px' });
  });

  it('is true straight away without IntersectionObserver', () => {
    vi.unstubAllGlobals();
    vi.stubGlobal('IntersectionObserver', undefined);
    render(<Probe />);
    expect(screen.getByText('seen')).toBeInTheDocument();
  });
});
