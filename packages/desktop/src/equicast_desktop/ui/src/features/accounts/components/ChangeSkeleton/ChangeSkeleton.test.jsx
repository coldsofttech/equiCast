import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { ChangeSkeleton } from './ChangeSkeleton.jsx';

describe('ChangeSkeleton', () => {
  it('announces that the change is loading', () => {
    render(<ChangeSkeleton />);
    expect(screen.getByRole('status')).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByText("Loading today's change…")).toBeInTheDocument();
  });
});
