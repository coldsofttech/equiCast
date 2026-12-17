import { act, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { LazySection } from './LazySection.jsx';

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

const reveal = () => act(() => observers.at(-1).callback([{ isIntersecting: true }]));

describe('LazySection', () => {
  it('keeps its content back until it is near the viewport', () => {
    const child = vi.fn(() => <p>Allocations</p>);
    const Child = child;
    const { container } = render(
      <LazySection>
        <Child />
      </LazySection>,
    );
    expect(screen.queryByText('Allocations')).not.toBeInTheDocument();
    expect(child).not.toHaveBeenCalled();
    expect(container.firstChild).toHaveClass('lazy-section-tall');
    expect(container.firstChild).toHaveAttribute('aria-hidden', 'true');
  });

  it('shows its content once it comes near, and keeps it', () => {
    render(
      <LazySection size="medium">
        <p>Transactions</p>
      </LazySection>,
    );
    reveal();
    expect(screen.getByText('Transactions')).toBeInTheDocument();
    expect(observers.at(-1).disconnected).toBe(true);
  });

  it('ignores an element that is still far away', () => {
    render(
      <LazySection>
        <p>Allocations</p>
      </LazySection>,
    );
    act(() => observers.at(-1).callback([{ isIntersecting: false }]));
    expect(screen.queryByText('Allocations')).not.toBeInTheDocument();
  });

  it('watches a margin around the viewport, so content starts just before it is needed', () => {
    render(
      <LazySection>
        <p>Allocations</p>
      </LazySection>,
    );
    expect(observers.at(-1).options.rootMargin).toBe('400px');
  });

  it('shows the content at once where IntersectionObserver is missing', () => {
    vi.stubGlobal('IntersectionObserver', undefined);
    render(
      <LazySection>
        <p>Allocations</p>
      </LazySection>,
    );
    expect(screen.getByText('Allocations')).toBeInTheDocument();
  });
});
