import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { DetailSkeleton } from './DetailSkeleton.jsx';

describe('DetailSkeleton', () => {
  it('announces what is loading and shows card rows for each section', () => {
    const { container } = render(<DetailSkeleton label="Loading account…" />);
    expect(screen.getByRole('status')).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByText('Loading account…')).toBeInTheDocument();
    expect(container.querySelectorAll('.holding-item')).toHaveLength(6);
  });

  it('shows one list for a pie', () => {
    const { container } = render(<DetailSkeleton label="Loading pie…" sections={1} />);
    expect(container.querySelectorAll('.holding-item')).toHaveLength(3);
  });
});
