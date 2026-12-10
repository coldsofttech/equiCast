import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { GoalStrip } from './GoalStrip.jsx';

const GOAL = {
  id: 1,
  name: 'House',
  status: 'active',
  currency: 'GBP',
  percent: 25,
  current_value: 250,
  target_amount: 1000,
  sources: [
    { account_id: 7, pie_id: null, share_type: 'percent', share_value: 50, over_allocated: true },
  ],
};

describe('GoalStrip', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('links the goals the account funds and warns when over-allocated', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(JSON.stringify([GOAL]), { status: 200 })),
    );
    render(
      <MemoryRouter>
        <GoalStrip accountId={7} />
      </MemoryRouter>,
    );
    expect(await screen.findByRole('link', { name: 'House' })).toHaveAttribute('href', '/goals/1');
    expect(screen.getByTitle('Share of this account')).toHaveTextContent('50% of this account');
    expect(screen.getByRole('alert')).toHaveTextContent('more than 100%');
  });
});
