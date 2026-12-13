import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ResetCacheCard } from './ResetCacheCard.jsx';

/** @param {() => Response} respond */
function mockApi(respond) {
  /** @type {{ path: string, method: string }[]} */
  const calls = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (path, options = {}) => {
      calls.push({ path, method: options.method ?? 'GET' });
      return respond();
    }),
  );
  return calls;
}

afterEach(() => vi.unstubAllGlobals());

describe('ResetCacheCard', () => {
  it('has no accessibility violations', async () => {
    mockApi(() => new Response(null, { status: 204 }));
    const { container } = render(<ResetCacheCard />);
    expect(await axe(container)).toHaveNoViolations();
  });

  it('resets the cache only after a confirmation', async () => {
    const calls = mockApi(() => new Response(null, { status: 204 }));
    render(<ResetCacheCard />);
    await userEvent.click(screen.getByRole('button', { name: 'Reset cache' }));
    expect(calls).toEqual([]);
    await userEvent.click(screen.getByRole('button', { name: 'Yes, reset cache' }));
    expect(await screen.findByRole('status')).toHaveTextContent('Cache reset');
    expect(calls).toEqual([{ path: '/api/v1/users/me/market/cache', method: 'DELETE' }]);
    expect(screen.getByRole('button', { name: 'Reset cache' })).toBeInTheDocument();
  });

  it('goes back without resetting when cancelled', async () => {
    const calls = mockApi(() => new Response(null, { status: 204 }));
    render(<ResetCacheCard />);
    await userEvent.click(screen.getByRole('button', { name: 'Reset cache' }));
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(calls).toEqual([]);
    expect(screen.getByRole('button', { name: 'Reset cache' })).toBeInTheDocument();
  });

  it('shows an error and keeps the confirmation when the reset fails', async () => {
    mockApi(() => Response.json({ detail: 'Reset failed' }, { status: 500 }));
    render(<ResetCacheCard />);
    await userEvent.click(screen.getByRole('button', { name: 'Reset cache' }));
    await userEvent.click(screen.getByRole('button', { name: 'Yes, reset cache' }));
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Yes, reset cache' })).toBeEnabled();
  });
});
