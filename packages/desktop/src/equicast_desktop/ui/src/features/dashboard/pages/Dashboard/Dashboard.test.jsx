import { StrictMode } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import config from '../../../../config/config.js';
import { Dashboard } from './Dashboard.jsx';

const USER = { id: 1, currency: 'GBP', first_name: 'Ada', last_name: 'Lovelace', username: 'ada' };
const ACCOUNTS = [
  { id: 7, name: 'ISA', icon: 'wallet', account_type: 'ISA', value: 0 },
  { id: 8, name: 'Pension', icon: 'wallet', account_type: 'SIPP', value: 0 },
];

/** @param {() => Response | Error} reply Builds what each accounts request resolves or rejects with. */
function mockApi(reply) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      if (/\/(watchlists|goals)/.test(String(url))) return new Response('[]', { status: 200 });
      const result = reply();
      if (result instanceof Error) throw result;
      return result;
    }),
  );
}

const accountsReply = (/** @type {unknown} */ body) => () =>
  new Response(JSON.stringify(body), { status: 200 });

function Where() {
  const { pathname, state } = useLocation();
  return <p data-testid="where">{pathname + (state?.create ? ' (create)' : '')}</p>;
}

/** @param {{ balancesHidden?: boolean, user?: Parameters<typeof Dashboard>[0]['user'] }} [options] */
function renderDashboard({ balancesHidden = false, user = USER } = {}) {
  return render(
    <StrictMode>
      <MemoryRouter initialEntries={['/dashboard']}>
        <Routes>
          <Route
            path="/dashboard"
            element={<Dashboard user={user} balancesHidden={balancesHidden} />}
          />
          <Route path="*" element={<Where />} />
        </Routes>
      </MemoryRouter>
    </StrictMode>,
  );
}

describe('Dashboard', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shows only the top accounts by the chosen sort', async () => {
    const many = [1, 2, 3, 4, 5].map((id) => ({
      id,
      name: `Account ${id}`,
      icon: 'wallet',
      account_type: 'ISA',
      value: id * 100,
      profit: 0,
      profit_pct: 0,
    }));
    mockApi(accountsReply(many));
    renderDashboard({ user: { ...USER, dashboard_accounts_sort: 'value' } });
    expect(await screen.findByText('Account 5')).toBeInTheDocument();
    expect(screen.getByText('Account 3')).toBeInTheDocument();
    expect(screen.queryByText('Account 2')).not.toBeInTheDocument();
  });

  it('greets the user by name and shows the net worth in their currency', async () => {
    mockApi(accountsReply([]));
    renderDashboard();

    expect(
      screen.getByRole('heading', {
        level: 1,
        name: /^Good (morning|afternoon|evening), Ada Lovelace$/,
      }),
    ).toBeInTheDocument();
    expect(screen.getByText('GBP')).toBeInTheDocument();
    expect(await screen.findByText('No accounts yet')).toBeInTheDocument();
  });

  it('falls back to the username and the default currency', async () => {
    mockApi(accountsReply([]));
    renderDashboard({ user: { id: 1, username: 'ada' } });

    expect(screen.getByRole('heading', { level: 1, name: /, ada$/ })).toBeInTheDocument();
    expect(screen.getByText(config.format.defaultCurrency)).toBeInTheDocument();
    await screen.findByText('No accounts yet');
  });

  it('lists each account with a link to its page', async () => {
    mockApi(accountsReply(ACCOUNTS));
    const { container } = renderDashboard();

    const link = await screen.findByRole('link', { name: 'ISA' });
    expect(link).toHaveAttribute('href', `${config.dock.routes.accounts}/7`);
    expect(screen.getByRole('link', { name: 'Pension' })).toBeInTheDocument();
    expect(screen.queryByText('No accounts yet')).not.toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('masks balances when they are hidden', async () => {
    mockApi(accountsReply(ACCOUNTS));
    renderDashboard({ balancesHidden: true });

    await screen.findByRole('link', { name: 'ISA' });
    expect(screen.getAllByText(config.format.mask).length).toBeGreaterThan(0);
    expect(screen.getAllByText(config.format.shortMask).length).toBe(ACCOUNTS.length);
    expect(screen.queryByText('0.00')).not.toBeInTheDocument();
  });

  it('shows balances when they are not hidden', async () => {
    mockApi(accountsReply(ACCOUNTS));
    renderDashboard();

    await screen.findByRole('link', { name: 'ISA' });
    expect(screen.getByText('0.00')).toBeInTheDocument();
    expect(screen.queryByText(config.format.mask)).not.toBeInTheDocument();
  });

  it('opens the accounts page ready to create one from the empty state', async () => {
    mockApi(accountsReply([]));
    renderDashboard();

    await userEvent.click(await screen.findByRole('button', { name: 'Create an account' }));

    expect(screen.getByTestId('where')).toHaveTextContent(
      `${config.dock.routes.accounts} (create)`,
    );
  });

  it('shows an empty goals section', async () => {
    mockApi(accountsReply([]));
    renderDashboard();

    expect(screen.getByRole('heading', { name: 'Goals' })).toBeInTheDocument();
    expect(await screen.findByText('No active goals')).toBeInTheDocument();
    await screen.findByText('No accounts yet');
  });

  it('tells the user when the accounts fail to load', async () => {
    mockApi(() => new Error('Network down'));
    renderDashboard();

    expect(await screen.findByRole('alert')).toHaveTextContent('Network down');
  });
});
