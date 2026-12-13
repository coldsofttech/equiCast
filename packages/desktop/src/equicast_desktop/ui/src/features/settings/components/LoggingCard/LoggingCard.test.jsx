import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { LoggingCard } from './LoggingCard.jsx';

function mockApi() {
  /** @type {{ path: string, method: string, body?: string }[]} */
  const calls = [];
  let level = 'WARNING';
  vi.stubGlobal(
    'fetch',
    vi.fn(async (path, options = {}) => {
      const method = options.method ?? 'GET';
      calls.push({ path, method, body: options.body });
      if (path === '/api/v1/logs/level' && method === 'PUT') {
        level = JSON.parse(options.body).level;
        return new Response(null, { status: 204 });
      }
      if (path === '/api/v1/logs/level') {
        return Response.json({ level, levels: ['WARNING', 'INFO', 'DEBUG'] });
      }
      return new Response(null, { status: 204 });
    }),
  );
  return calls;
}

afterEach(() => vi.unstubAllGlobals());

describe('LoggingCard', () => {
  it('has no accessibility violations', async () => {
    mockApi();
    const { container } = render(<LoggingCard />);
    await screen.findByRole('option', { name: /Everything/ });
    expect(await axe(container)).toHaveNoViolations();
  });

  it('changes the level at once', async () => {
    const calls = mockApi();
    render(<LoggingCard />);
    await screen.findByRole('option', { name: /Everything/ });
    await userEvent.selectOptions(screen.getByLabelText('Detail'), 'DEBUG');
    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Saved'));
    expect(calls.find((call) => call.method === 'PUT')?.body).toBe('{"level":"DEBUG"}');
  });

  it('deletes the logs only after a confirmation', async () => {
    const calls = mockApi();
    render(<LoggingCard />);
    await screen.findByRole('option', { name: /Everything/ });
    await userEvent.click(screen.getByRole('button', { name: 'Delete logs' }));
    expect(calls.some((call) => call.method === 'DELETE')).toBe(false);
    await userEvent.click(screen.getByRole('button', { name: 'Yes, delete logs' }));
    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Logs deleted'));
    expect(calls.some((call) => call.method === 'DELETE' && call.path === '/api/v1/logs')).toBe(
      true,
    );
  });
});
