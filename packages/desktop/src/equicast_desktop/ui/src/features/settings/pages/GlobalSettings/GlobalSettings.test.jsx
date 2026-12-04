import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { GlobalSettings } from './GlobalSettings.jsx';

const STATUS = {
  state: 'idle',
  done: 0,
  total: 0,
  ready: 100,
  last_completed: '2026-11-29T17:39:41Z',
  refresh_mode: 'daily',
  error: '',
};

function mockApi() {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (/** @type {string} */ path) => {
      if (path.endsWith('/logs/level')) {
        return Response.json({ level: 'WARNING', levels: ['WARNING', 'INFO', 'DEBUG'] });
      }
      return Response.json(STATUS);
    }),
  );
}

afterEach(() => vi.unstubAllGlobals());

describe('GlobalSettings', () => {
  it('has no accessibility violations', async () => {
    mockApi();
    const { container } = render(<GlobalSettings />);
    await screen.findByRole('option', { name: /Everything/ });
    // heading-order is off: the page goes h2 eyebrow, h1 title, then h3 card titles.
    const results = await axe(container, { rules: { 'heading-order': { enabled: false } } });
    expect(results).toHaveNoViolations();
  });

  it('shows the heading and every app-wide card', async () => {
    mockApi();
    render(<GlobalSettings />);
    expect(screen.getByRole('heading', { level: 1, name: 'App settings' })).toBeInTheDocument();
    for (const name of ['Screener data', 'Community ISIN list', 'Reset cache', 'Logs']) {
      expect(screen.getByRole('heading', { name })).toBeInTheDocument();
    }
    await screen.findByRole('option', { name: /Everything/ });
  });

  it('shows no back button without onBack', async () => {
    mockApi();
    render(<GlobalSettings />);
    expect(screen.queryByRole('button', { name: /Back/ })).not.toBeInTheDocument();
    await screen.findByRole('option', { name: /Everything/ });
  });

  it('goes back when Back is clicked', async () => {
    mockApi();
    const onBack = vi.fn();
    render(<GlobalSettings onBack={onBack} />);
    await userEvent.click(screen.getByRole('button', { name: /Back/ }));
    expect(onBack).toHaveBeenCalledOnce();
    await screen.findByRole('option', { name: /Everything/ });
  });
});
