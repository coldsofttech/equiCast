import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ChartSkeleton } from './ChartSkeleton.jsx';

describe('ChartSkeleton', () => {
  it('announces what is loading', () => {
    render(<ChartSkeleton label="Loading prices…" />);
    expect(screen.getByRole('status')).toHaveTextContent('Loading prices…');
    expect(screen.getByRole('status')).toHaveAttribute('aria-busy', 'true');
  });
});
