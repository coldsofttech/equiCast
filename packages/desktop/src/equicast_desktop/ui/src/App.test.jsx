import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { App } from './App.jsx';

/** @param {{ registered: boolean }} options */
function mockApi({ registered }) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (path) => {
      /** @type {object} */
      let body = { id: 1, username: 'ada' };
      if (path.endsWith('/login')) body = { token: 't', user: body };
      else if (path.endsWith('/status')) body = { registered };
      else if (path.endsWith('/recovery/questions')) body = { sets: [] };
      else if (/\/users\/me\/accounts$/.test(path)) body = [];
      else if (/\/users\/me\/watchlists$/.test(path)) body = [];
      else if (/\/users\/me\/recovery$/.test(path)) body = { questions: [1, 2, 3] };
      return new Response(JSON.stringify(body), { status: 200 });
    }),
  );
}

async function signIn() {
  await userEvent.type(await screen.findByLabelText('Username'), 'ada');
  await userEvent.type(screen.getByLabelText('Password'), 'correct horse');
  await userEvent.click(screen.getByRole('button', { name: 'Continue' }));
}

describe('App', () => {
  beforeEach(() => {
    localStorage.clear();
    window.location.hash = '';
    mockApi({ registered: true });
  });

  afterEach(() => vi.unstubAllGlobals());

  it('shows the sign-in screen first', async () => {
    render(<App />);
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Dashboard' })).not.toBeInTheDocument();
  });

  it('offers to create the account on first run', async () => {
    mockApi({ registered: false });
    render(<App />);
    expect(await screen.findByRole('heading', { name: 'Create your account' })).toBeInTheDocument();
  });

  it('switches between sign in and create account', async () => {
    render(<App />);
    await userEvent.click(await screen.findByRole('tab', { name: 'Create account' }));
    expect(screen.getByRole('heading', { name: 'Create your account' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('tab', { name: 'Sign in' }));
    expect(screen.getByRole('heading', { name: 'Welcome back' })).toBeInTheDocument();
  });

  it('shows the dashboard with empty accounts and goals after signing in', async () => {
    render(<App />);
    await signIn();
    expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeInTheDocument();
    expect(await screen.findByText('No accounts yet')).toBeInTheDocument();
    expect(screen.getByText('No active goals')).toBeInTheDocument();
  });

  it('logs out from the account menu', async () => {
    render(<App />);
    await signIn();
    await userEvent.click(await screen.findByRole('button', { name: 'Account menu' }));
    expect(screen.getByText('ada')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('menuitem', { name: 'Log out' }));
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument();
  });

  it('toggles the theme and remembers it', async () => {
    render(<App />);
    await signIn();
    await userEvent.click(await screen.findByRole('button', { name: 'Theme: Dark' }));
    await userEvent.click(screen.getByRole('menuitemradio', { name: 'Light' }));
    expect(document.documentElement.dataset.theme).toBe('light');
    expect(localStorage.getItem('equicast.theme')).toBe('light');
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<App />);
    await screen.findByRole('heading', { name: 'Welcome back' });
    expect(await axe(container)).toHaveNoViolations();
  });
});
