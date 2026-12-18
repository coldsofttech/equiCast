import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { DashboardGoalsSkeleton } from './DashboardGoalsSkeleton.jsx';

describe('DashboardGoalsSkeleton', () => {
  it('announces loading and shows the requested number of goals', () => {
    render(<DashboardGoalsSkeleton count={3} />);
    expect(screen.getByRole('status', { name: 'Goals' })).toHaveAttribute('aria-busy', 'true');
    expect(screen.getByText('Loading goals…')).toBeInTheDocument();
    expect(document.querySelectorAll('li')).toHaveLength(3);
  });
});
