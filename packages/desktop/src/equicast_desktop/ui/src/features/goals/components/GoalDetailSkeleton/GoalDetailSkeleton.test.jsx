import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { GoalDetailSkeleton } from './GoalDetailSkeleton.jsx';

describe('GoalDetailSkeleton', () => {
  it('announces loading', () => {
    render(<GoalDetailSkeleton />);
    expect(screen.getByRole('status', { name: 'Goal' })).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByText('Loading goal…')).toBeInTheDocument();
  });
});
