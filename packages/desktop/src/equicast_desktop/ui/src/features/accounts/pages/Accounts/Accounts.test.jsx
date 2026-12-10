import { StrictMode } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Accounts } from './Accounts.jsx';

const api = vi.hoisted(() => ({
  createAccount: vi.fn(),
  listAccounts: vi.fn(),
  useAccountTypes: () => [{ code: 'ISA', name: 'Individual Savings Account' }],
}));
vi.mock('../../../../api/accounts/index.js', () => api);

const isa = {
  id: 7,
  name: 'Main ISA',
  description: 'Long term',
  icon: '',
  account_type: 'ISA',
  vendor: 'Vanguard',
  value: 0,
  profit: 0,
  profit_pct: 1,
};

/** @param {{ balancesHidden?: boolean, state?: object }} [options] */
function renderPage({ balancesHidden = false, state = undefined } = {}) {
  return render(
    <StrictMode>
      <MemoryRouter initialEntries={[{ pathname: '/accounts', state }]}>
        <Accounts user={{ id: 1, currency: 'GBP' }} balancesHidden={balancesHidden} />
      </MemoryRouter>
    </StrictMode>,
  );
}

describe('Accounts', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    api.listAccounts.mockResolvedValue([isa]);
  });

  it('lists the accounts, each linking to its page', async () => {
    const { container } = renderPage();
    const link = await screen.findByRole('link', { name: 'Main ISA' });
    expect(api.listAccounts).toHaveBeenCalledWith();
    expect(link).toHaveAttribute('href', '/accounts/7');
    expect(screen.getByText('Vanguard')).toBeInTheDocument();
    expect(screen.getByText('Long term')).toBeInTheDocument();
    expect(screen.getByText('£0.00')).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows an empty state when there are no accounts', async () => {
    api.listAccounts.mockResolvedValue([]);
    renderPage();
    expect(await screen.findByText('No accounts yet')).toBeInTheDocument();
  });

  it('hides the balances when asked', async () => {
    renderPage({ balancesHidden: true });
    await screen.findByRole('link', { name: 'Main ISA' });
    expect(screen.queryByText('£0.00')).not.toBeInTheDocument();
    expect(screen.getAllByText('••••••').length).toBeGreaterThan(0);
  });

  it('shows a failed load instead of the empty state', async () => {
    api.listAccounts.mockRejectedValue(new Error('Server unavailable'));
    renderPage();
    expect(await screen.findByRole('alert')).toHaveTextContent('Server unavailable');
    expect(screen.queryByText('No accounts yet')).not.toBeInTheDocument();
  });

  it('creates an account from the drawer and adds it to the list', async () => {
    const user = userEvent.setup();
    api.listAccounts.mockResolvedValue([]);
    api.createAccount.mockResolvedValue({ ...isa, id: 8, name: 'Work pension' });
    renderPage();
    await screen.findByText('No accounts yet');
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    const name = screen.getByRole('textbox', { name: /Name/ });
    await user.type(name, 'Work pension');
    const form = /** @type {HTMLElement} */ (name.closest('form'));
    await user.click(within(form).getByRole('button', { name: 'Create account' }));
    expect(await screen.findByRole('link', { name: 'Work pension' })).toBeInTheDocument();
    expect(api.createAccount).toHaveBeenCalledWith(
      expect.objectContaining({ name: 'Work pension', account_type: 'ISA', icon: null }),
    );
    expect(screen.queryByRole('textbox', { name: /Name/ })).not.toBeInTheDocument();
  });

  it('opens the create drawer straight away when asked to by the route', async () => {
    renderPage({ state: { create: true } });
    expect(await screen.findByRole('textbox', { name: /Name/ })).toBeInTheDocument();
  });
});
