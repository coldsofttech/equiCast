import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { CommunityIsinCard } from './CommunityIsinCard.jsx';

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

describe('CommunityIsinCard', () => {
  it('has no accessibility violations', async () => {
    mockApi(() => Response.json({ updated: true }));
    const { container } = render(<CommunityIsinCard />);
    expect(await axe(container)).toHaveNoViolations();
  });

  it('refreshes the list and says it was updated', async () => {
    const calls = mockApi(() => Response.json({ updated: true }));
    render(<CommunityIsinCard />);
    await userEvent.click(screen.getByRole('button', { name: 'Refresh now' }));
    expect(await screen.findByRole('status')).toHaveTextContent('Community list updated');
    expect(calls).toEqual([{ path: '/api/v1/isin/community/refresh', method: 'POST' }]);
  });

  it('says when the list is already up to date', async () => {
    mockApi(() => Response.json({ updated: false }));
    render(<CommunityIsinCard />);
    await userEvent.click(screen.getByRole('button', { name: 'Refresh now' }));
    expect(await screen.findByRole('status')).toHaveTextContent('Community list is up to date');
  });

  it('shows an error when the refresh fails', async () => {
    mockApi(() => Response.json({ detail: 'Refresh failed' }, { status: 500 }));
    render(<CommunityIsinCard />);
    await userEvent.click(screen.getByRole('button', { name: 'Refresh now' }));
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Refresh now' })).toBeEnabled();
  });
});
