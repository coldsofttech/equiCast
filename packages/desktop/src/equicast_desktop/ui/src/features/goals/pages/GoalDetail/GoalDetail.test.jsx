import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { GoalDetail } from './GoalDetail.jsx';

const GOAL = {
  id: 1,
  name: 'House',
  status: 'active',
  purpose: 'buy_home',
  description: '',
  currency: 'GBP',
  current_value: 500,
  target_amount: 4000,
  target_date: null,
  percent: 12.5,
  remaining: 3500,
  over: 0,
  days_left: null,
  unpriced_count: 0,
  sources: [
    {
      account_id: null,
      pie_id: 3,
      pie_account_id: 7,
      name: 'Growth',
      share_type: 'percent',
      share_value: 50,
      value: 500,
      over_allocated: false,
    },
  ],
};

describe('GoalDetail', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shows the figures and links each source', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(JSON.stringify([GOAL]), { status: 200 })),
    );
    render(
      <MemoryRouter initialEntries={['/goals/1']}>
        <Routes>
          <Route path="/goals/:goalId" element={<GoalDetail user={{}} />} />
        </Routes>
      </MemoryRouter>,
    );
    expect(await screen.findByRole('heading', { name: 'House' })).toBeInTheDocument();
    expect(screen.getByText('£3,500.00')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Growth' })).toHaveAttribute(
      'href',
      '/accounts/7/pies/3',
    );
  });
});
