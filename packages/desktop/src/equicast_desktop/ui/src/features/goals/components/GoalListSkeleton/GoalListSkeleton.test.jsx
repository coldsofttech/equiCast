import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { GoalListSkeleton } from './GoalListSkeleton.jsx';

describe('GoalListSkeleton', () => {
  it('announces loading and shows the requested number of rows', () => {
    render(<GoalListSkeleton count={3} />);
    expect(screen.getByRole('status', { name: 'Goals' })).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByText('Loading goals…')).toBeInTheDocument();
    expect(document.querySelectorAll('li')).toHaveLength(3);
  });
});
