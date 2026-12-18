import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';
import { HoldingSkeleton } from './HoldingSkeleton.jsx';

it('announces what is loading as a busy status', () => {
  render(<HoldingSkeleton label="Loading AMD…" />);
  const status = screen.getByRole('status');
  expect(status).toHaveAttribute('aria-busy', 'true');
  expect(status).toHaveTextContent('Loading AMD…');
});

it('hides its shapes from assistive technology', () => {
  const { container } = render(<HoldingSkeleton label="Loading AMD…" />);
  expect(container.querySelectorAll('.skeleton-block').length).toBeGreaterThan(10);
  for (const block of container.querySelectorAll('.skeleton-block')) {
    expect(block).toHaveAttribute('aria-hidden', 'true');
  }
});
