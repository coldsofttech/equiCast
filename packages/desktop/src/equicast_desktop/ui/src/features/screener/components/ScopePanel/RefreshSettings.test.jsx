import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { RefreshSettings } from './RefreshSettings.jsx';

const IDLE = {
  state: 'idle',
  done: 0,
  total: 0,
  ready: 100,
  last_completed: '2026-11-29T17:39:41Z',
  refresh_mode: 'daily',
  error: '',
};

/** @param {Record<string, unknown>} initial */
function mockStatus(initial) {
  let current = initial;
  /** @type {{ path: string, method: string, body?: string }[]} */
  const calls = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (path, options = {}) => {
      calls.push({ path, method: options.method ?? 'GET', body: options.body });
      if (path.endsWith('/refresh-mode') && options.method === 'PUT') {
        current = { ...current, refresh_mode: JSON.parse(options.body).mode };
        return new Response(null, { status: 204 });
      }
      if (path.endsWith('/screener/reset') && options.method === 'POST') {
        current = { ...current, state: 'running', done: 0, total: 10, last_completed: null };
        return new Response(null, { status: 202 });
      }
      if (path.endsWith('/screener/refresh')) {
        current = { ...current, state: 'running', done: 5, total: 10 };
        return new Response(null, { status: 202 });
      }
      return new Response(JSON.stringify(current), { status: 200 });
    }),
  );
  return calls;
}

describe('RefreshSettings', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shows the refresh mode and when the data was last refreshed', async () => {
    mockStatus(IDLE);
    const { container } = render(<RefreshSettings />);

    expect(await screen.findByText(/Last refreshed/)).toBeInTheDocument();
    expect(screen.getByLabelText('Refresh')).toHaveValue('daily');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('saves a new refresh mode when Save changes is pressed', async () => {
    const calls = mockStatus(IDLE);
    render(<RefreshSettings />);
    await screen.findByText(/Last refreshed/);

    await userEvent.selectOptions(screen.getByLabelText('Refresh'), 'manual');
    expect(calls.some((call) => call.method === 'PUT')).toBe(false);
    await userEvent.click(screen.getByRole('button', { name: 'Apply refresh settings' }));

    await waitFor(() => expect(screen.getByLabelText('Refresh')).toHaveValue('manual'));
    const put = calls.find((call) => call.method === 'PUT');
    expect(JSON.parse(put?.body ?? 'null')).toEqual({ mode: 'manual' });
  });

  it('starts a refresh and shows its progress', async () => {
    mockStatus(IDLE);
    render(<RefreshSettings />);

    await userEvent.click(await screen.findByRole('button', { name: 'Refresh now' }));

    expect(await screen.findByText(/Refreshing… 5 of 10/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Refresh now' })).toBeDisabled();
  });

  it('resets the cache only on a second click of the same button', async () => {
    const calls = mockStatus(IDLE);
    const onStarted = vi.fn();
    render(<RefreshSettings onStarted={onStarted} />);

    await userEvent.click(await screen.findByRole('button', { name: 'Reset cache' }));
    expect(calls.some((call) => call.path.endsWith('/screener/reset'))).toBe(false);

    await userEvent.click(screen.getByRole('button', { name: 'Click again to confirm' }));

    expect(await screen.findByText(/Refreshing… 0 of 10/)).toBeInTheDocument();
    expect(calls.filter((call) => call.path.endsWith('/screener/reset'))).toHaveLength(1);
    expect(onStarted).toHaveBeenCalledTimes(1);
    expect(screen.getByRole('button', { name: 'Reset cache' })).toBeInTheDocument();
  });

  it('cancels the reset when focus leaves the button', async () => {
    const calls = mockStatus(IDLE);
    render(<RefreshSettings />);

    await userEvent.click(await screen.findByRole('button', { name: 'Reset cache' }));
    await userEvent.click(screen.getByLabelText('Refresh'));

    expect(screen.getByRole('button', { name: 'Reset cache' })).toBeInTheDocument();
    expect(calls.some((call) => call.path.endsWith('/screener/reset'))).toBe(false);
  });

  it('says so when it has never refreshed, and why the last refresh stopped', async () => {
    mockStatus({ ...IDLE, last_completed: null, state: 'failed', error: 'offline' });
    render(<RefreshSettings />);

    expect(await screen.findByText('Not refreshed yet')).toBeInTheDocument();
    expect(screen.getByRole('alert')).toHaveTextContent('offline');
  });
});
