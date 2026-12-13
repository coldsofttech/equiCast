import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { DashboardGoals } from './DashboardGoals.jsx';

const goals = [1, 2, 3, 4].map((id) => ({
  id,
  name: `Goal ${id}`,
  status: 'active',
  purpose: 'holiday',
  currency: 'GBP',
  current_value: 10,
  target_date: null,
  percent: 10,
  unpriced_count: 0,
}));

describe('DashboardGoals', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shows the first three active goals with balances hidden', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(JSON.stringify(goals), { status: 200 })),
    );
    render(
      <MemoryRouter>
        <DashboardGoals hidden />
      </MemoryRouter>,
    );
    expect(await screen.findByRole('link', { name: 'Goal 3' })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Goal 4' })).not.toBeInTheDocument();
    expect(screen.getAllByText('••••••')).toHaveLength(3);
  });
});
