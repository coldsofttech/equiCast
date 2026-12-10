import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { CompactBar } from './CompactBar.jsx';

describe('CompactBar', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('names what is open once the heading is out of view', () => {
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        constructor(callback) {
          this.callback = callback;
        }
        observe() {
          this.callback([{ isIntersecting: false }]);
        }
        disconnect() {}
      },
    );
    render(
      <CompactBar headingRef={{ current: document.body }} name="House">
        12%
      </CompactBar>,
    );
    expect(screen.getByText('House')).toBeInTheDocument();
    expect(screen.getByText('12%')).toBeInTheDocument();
  });
});
