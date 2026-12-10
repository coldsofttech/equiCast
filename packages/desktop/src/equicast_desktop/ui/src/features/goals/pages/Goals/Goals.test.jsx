import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { Goals } from './Goals.jsx';

const goal = (id, name, status) => ({
  id,
  name,
  status,
  purpose: 'holiday',
  custom_purpose: '',
  position: id,
  currency: 'GBP',
  current_value: 50,
  target_amount: 100,
  target_date: null,
  percent: 50,
  unpriced_count: 0,
  sources: [],
});

describe('Goals', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.clear();
  });

  it('hides achieved goals until asked and filters by name', async () => {
    const goals = [goal(1, 'Japan', 'active'), goal(2, 'Rome', 'achieved')];
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(JSON.stringify(goals), { status: 200 })),
    );
    render(
      <MemoryRouter>
        <Goals user={{}} />
      </MemoryRouter>,
    );
    expect(await screen.findByRole('link', { name: 'Japan' })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Rome' })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('checkbox', { name: 'Show achieved / archived' }));
    expect(screen.getByRole('link', { name: 'Rome' })).toBeInTheDocument();
    await userEvent.type(screen.getByRole('searchbox', { name: 'Search' }), 'rom');
    expect(screen.queryByRole('link', { name: 'Japan' })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Reset' }));
    expect(screen.getByRole('link', { name: 'Japan' })).toBeInTheDocument();
  });
});
