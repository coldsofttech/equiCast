import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MarketDataCard } from './MarketDataCard.jsx';

/** @param {Record<string, unknown>} [overrides] */
function mockApi(overrides = {}) {
  /** @type {{ path: string, method: string, body?: string }[]} */
  const calls = [];
  const status = {
    state: 'idle',
    done: 0,
    total: 0,
    pending: 0,
    last_completed: '2026-12-17T10:00:00+00:00',
    error: '',
    rate_limited: false,
    threads: 0,
    max_threads: 4,
    refresh_minutes: 5,
    ...overrides,
  };
  vi.stubGlobal(
    'fetch',
    vi.fn(async (path, options = {}) => {
      const method = options.method ?? 'GET';
      calls.push({ path, method, body: options.body });
      if (path === '/api/v1/users/me/market/sync/status') return Response.json(status);
      return new Response(null, { status: method === 'POST' ? 202 : 204 });
    }),
  );
  return calls;
}

afterEach(() => vi.unstubAllGlobals());

describe('MarketDataCard', () => {
  it('has no accessibility violations', async () => {
    mockApi();
    const { container } = render(<MarketDataCard />);
    await screen.findByRole('status');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows when the data was last updated', async () => {
    mockApi();
    render(<MarketDataCard />);
    expect(await screen.findByRole('status')).toHaveTextContent(/Up to date as of/);
  });

  it('shows progress and offers a restart while running', async () => {
    mockApi({ state: 'running', done: 3, total: 10 });
    render(<MarketDataCard />);
    expect(await screen.findByRole('status')).toHaveTextContent('Updating: 3 of 10');
    expect(screen.queryByRole('button', { name: 'Update now' })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Restart update' })).toBeEnabled();
  });

  it('starts an update', async () => {
    const calls = mockApi();
    render(<MarketDataCard />);
    await screen.findByRole('status');
    await userEvent.click(screen.getByRole('button', { name: 'Update now' }));
    await waitFor(() =>
      expect(calls.some((c) => c.path === '/api/v1/users/me/market/sync/refresh')).toBe(true),
    );
  });

  it('saves the number of requests at once', async () => {
    const calls = mockApi();
    render(<MarketDataCard />);
    await screen.findByRole('status');
    const field = screen.getByLabelText('Requests at once');
    await userEvent.clear(field);
    await userEvent.type(field, '2{Enter}');
    await waitFor(() => expect(calls.find((c) => c.method === 'PUT')?.body).toBe('{"threads":2}'));
  });

  it('saves how often prices refresh', async () => {
    const calls = mockApi();
    render(<MarketDataCard />);
    await screen.findByRole('status');
    await userEvent.selectOptions(screen.getByLabelText('Live price refresh (minutes)'), '10');
    await waitFor(() =>
      expect(calls.find((c) => c.path.endsWith('/sync/refresh-minutes'))?.body).toBe(
        '{"minutes":10}',
      ),
    );
  });
});
