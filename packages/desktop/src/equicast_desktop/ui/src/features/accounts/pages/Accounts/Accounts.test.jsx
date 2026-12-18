import { StrictMode } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Accounts } from './Accounts.jsx';

const api = vi.hoisted(() => ({
  createAccount: vi.fn(),
  listAccountsPage: vi.fn(),
  getAccountsTotals: vi.fn(),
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
  holdings_count: 150,
  pies_count: 3,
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
    api.listAccountsPage.mockResolvedValue({ total: 1, items: [isa] });
    api.getAccountsTotals.mockResolvedValue({
      value: 0,
      profit: 0,
      profit_pct: 0,
      unpriced_count: 0,
    });
  });

  it('lists the accounts, each linking to its page', async () => {
    const { container } = renderPage();
    const link = await screen.findByRole('link', { name: 'Main ISA' });
    expect(api.listAccountsPage).toHaveBeenCalledWith(1, expect.any(Number), 'value', 'desc');
    expect(link).toHaveAttribute('href', '/accounts/7');
    expect(screen.getByText('Vanguard')).toBeInTheDocument();
    expect(screen.getByText('£0.00')).toBeInTheDocument();
    expect(screen.getByText('150')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('sorts by a column, flipping the order on a second click', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByRole('link', { name: 'Main ISA' });
    expect(screen.getByRole('columnheader', { name: /Total value/ })).toHaveAttribute(
      'aria-sort',
      'descending',
    );
    await user.click(screen.getByRole('button', { name: 'Name' }));
    expect(api.listAccountsPage).toHaveBeenLastCalledWith(1, expect.any(Number), 'name', 'asc');
    await user.click(screen.getByRole('button', { name: /Name/ }));
    expect(api.listAccountsPage).toHaveBeenLastCalledWith(1, expect.any(Number), 'name', 'desc');
  });

  it('pages through the accounts', async () => {
    const user = userEvent.setup();
    api.listAccountsPage.mockImplementation(async (page) => ({
      total: 40,
      items: [{ ...isa, id: page, name: `Account ${page}` }],
    }));
    renderPage();
    await screen.findByRole('link', { name: 'Account 1' });
    await user.click(screen.getByRole('button', { name: 'Next' }));
    expect(await screen.findByRole('link', { name: 'Account 2' })).toBeInTheDocument();
    expect(api.listAccountsPage).toHaveBeenLastCalledWith(2, expect.any(Number), 'value', 'desc');
  });

  it('shows an empty state when there are no accounts', async () => {
    api.listAccountsPage.mockResolvedValue({ total: 0, items: [] });
    renderPage();
    expect(await screen.findByText('No accounts yet')).toBeInTheDocument();
    expect(screen.queryByRole('navigation', { name: 'Pages' })).not.toBeInTheDocument();
  });

  it('hides the balances when asked', async () => {
    renderPage({ balancesHidden: true });
    await screen.findByRole('link', { name: 'Main ISA' });
    expect(screen.queryByText('£0.00')).not.toBeInTheDocument();
    expect(screen.getAllByText('••••••').length).toBeGreaterThan(0);
  });

  it('shows a failed load instead of the empty state', async () => {
    api.listAccountsPage.mockRejectedValue(new Error('Server unavailable'));
    renderPage();
    expect(await screen.findByRole('alert')).toHaveTextContent('Server unavailable');
    expect(screen.queryByText('No accounts yet')).not.toBeInTheDocument();
  });

  it('creates an account from the drawer and adds it to the list', async () => {
    const user = userEvent.setup();
    // The list is empty until the account is created, however often StrictMode loads it.
    let created = false;
    api.createAccount.mockImplementation(async () => {
      created = true;
      return { ...isa, id: 8, name: 'Work pension' };
    });
    api.listAccountsPage.mockImplementation(async () =>
      created
        ? { total: 1, items: [{ ...isa, id: 8, name: 'Work pension' }] }
        : { total: 0, items: [] },
    );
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
