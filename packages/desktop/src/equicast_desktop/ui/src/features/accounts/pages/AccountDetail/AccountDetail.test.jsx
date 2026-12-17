import { StrictMode } from 'react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { act, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AccountDetail } from './AccountDetail.jsx';

const api = vi.hoisted(() => ({
  createHolding: vi.fn(),
  createPie: vi.fn(),
  getAccount: vi.fn(),
  getAccountInfo: vi.fn(),
  previewImport: vi.fn(),
  commitImport: vi.fn(),
  removeAccount: vi.fn(),
  updateAccount: vi.fn(),
  useAccountTypes: () => [{ code: 'ISA', name: 'Individual Savings Account' }],
}));
// Whatever a test does not set up stays pending, so cards that load their own figures stay quiet.
vi.mock('../../../../api/accounts/index.js', async (importOriginal) => ({
  ...Object.fromEntries(
    Object.keys(await importOriginal()).map((name) => [name, () => new Promise(() => {})]),
  ),
  ...api,
}));

// The search fetches its own data and has its own tests; stand in a single result.
vi.mock('../../../../shared/components/HoldingSearch/HoldingSearch.jsx', () => ({
  /** @param {{ onSelect: (item: object) => void }} props */
  HoldingSearch: ({ onSelect }) => (
    <button
      type="button"
      onClick={() =>
        onSelect({
          symbol: 'VWRL.L',
          name: 'Vanguard FTSE All-World',
          exchange: 'LSE',
          instrument_type: 'ETF',
          website: 'https://vanguard.example',
        })
      }
    >
      Pick VWRL
    </button>
  ),
}));

const account = {
  id: 7,
  name: 'Main ISA',
  description: 'Long term',
  icon: '',
  account_type: 'ISA',
  vendor: 'Vanguard',
};
const holding = {
  id: 1,
  ticker: 'VWRL.L',
  name: 'Vanguard FTSE All-World',
  instrument_type: 'ETF',
  icon_url: null,
  quantity: 2,
  average_price: 100,
  value: 200,
  profit: 0,
  profit_pct: 0,
};
const pie = { id: 3, name: 'Growth', description: 'Tech', icon: '', holdings: [] };

function renderPage({ balancesHidden = false } = {}) {
  return render(
    <StrictMode>
      <MemoryRouter initialEntries={['/accounts/7']}>
        <Routes>
          <Route
            path="/accounts/:accountId"
            element={
              <AccountDetail user={{ id: 1, currency: 'GBP' }} balancesHidden={balancesHidden} />
            }
          />
          <Route path="/accounts" element={<h1>Accounts list</h1>} />
        </Routes>
      </MemoryRouter>
    </StrictMode>,
  );
}

/** Opens the delete confirmation and presses its Delete account button. */
async function confirmDelete() {
  const user = userEvent.setup();
  await screen.findByRole('heading', { name: 'Main ISA' });
  await user.click(screen.getByRole('button', { name: 'Delete account' }));
  const drawer = /** @type {HTMLElement} */ (
    screen.getByText(/permanently delete/).closest('.spotlight-confirm')
  );
  await user.click(within(drawer).getByRole('button', { name: 'Delete account' }));
}

describe('AccountDetail', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        observe() {}
        disconnect() {}
      },
    );
    vi.resetAllMocks();
    api.getAccount.mockResolvedValue({ ...account, holdings: [holding], pies: [pie] });
    api.getAccountInfo.mockResolvedValue(account);
  });

  it('shows the account with its pies and holdings', async () => {
    const { container } = renderPage();
    expect(await screen.findByRole('heading', { name: 'Main ISA' })).toBeInTheDocument();
    expect(api.getAccount).toHaveBeenCalledWith(7);
    expect(screen.getByText('Vanguard')).toBeInTheDocument();
    expect(screen.getByText('Long term')).toBeInTheDocument();
    expect(screen.getByText('Growth')).toBeInTheDocument();
    expect(screen.getByText('VWRL.L')).toBeInTheDocument();
    expect(screen.getByText(/^2 shares ·/)).toBeInTheDocument();
    expect(screen.getByText('£200.00')).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows empty states when there are no pies or holdings', async () => {
    api.getAccount.mockResolvedValue({ ...account, holdings: [], pies: [] });
    renderPage();
    expect(await screen.findByText('No pies yet')).toBeInTheDocument();
    expect(screen.getByText('No direct holdings')).toBeInTheDocument();
  });

  it('hides the balances when asked', async () => {
    renderPage({ balancesHidden: true });
    await screen.findByRole('heading', { name: 'Main ISA' });
    expect(screen.queryByText('£200.00')).not.toBeInTheDocument();
    expect(screen.getAllByText('••••••').length).toBeGreaterThan(0);
  });

  it('shows a failed load with a way back', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    api.getAccountInfo.mockRejectedValue(new Error('Account not found'));
    renderPage();
    // The details are asked for again three times before the error is shown.
    await act(() => vi.advanceTimersByTimeAsync(10_000));
    vi.useRealTimers();
    // StrictMode runs the first load twice.
    expect(api.getAccountInfo).toHaveBeenCalledTimes(5);
    expect(await screen.findByRole('alert')).toHaveTextContent('Account not found');
    expect(screen.getByRole('link', { name: 'Back to accounts' })).toHaveAttribute(
      'href',
      '/accounts',
    );
  });

  it('saves edits to the account', async () => {
    const user = userEvent.setup();
    api.updateAccount.mockResolvedValue({ ...account, name: 'Renamed ISA' });
    renderPage();
    await screen.findByRole('heading', { name: 'Main ISA' });
    await user.click(screen.getByRole('button', { name: 'Edit account' }));
    const name = screen.getByRole('textbox', { name: /Name/ });
    await user.clear(name);
    await user.type(name, 'Renamed ISA');
    await user.click(screen.getByRole('button', { name: 'Save changes' }));
    expect(await screen.findByRole('heading', { name: 'Renamed ISA' })).toBeInTheDocument();
    expect(api.updateAccount).toHaveBeenCalledWith(
      7,
      expect.objectContaining({ name: 'Renamed ISA' }),
    );
    expect(screen.queryByRole('textbox', { name: /Name/ })).not.toBeInTheDocument();
  });

  it('adds a pie', async () => {
    const user = userEvent.setup();
    api.createPie.mockResolvedValue({
      id: 4,
      name: 'Income',
      description: '',
      icon: '',
      holdings: [],
    });
    renderPage();
    await screen.findByRole('heading', { name: 'Main ISA' });
    await user.click(screen.getByRole('button', { name: 'Add Pie' }));
    await user.type(screen.getByRole('textbox', { name: /Name/ }), 'Income');
    await user.click(screen.getByRole('button', { name: 'Add pie' }));
    expect(await screen.findByText('Income')).toBeInTheDocument();
    expect(api.createPie).toHaveBeenCalledWith(7, {
      name: 'Income',
      description: '',
      icon: null,
    });
  });

  it('adds a holding picked from the search', async () => {
    const user = userEvent.setup();
    api.getAccount.mockResolvedValue({ ...account, holdings: [], pies: [pie] });
    api.createHolding.mockResolvedValue(holding);
    renderPage();
    await screen.findByRole('heading', { name: 'Main ISA' });
    await user.click(screen.getByRole('button', { name: 'Add Holding' }));
    await user.click(screen.getByRole('button', { name: 'Pick VWRL' }));
    expect(await screen.findByText(/^2 shares ·/)).toBeInTheDocument();
    expect(api.createHolding).toHaveBeenCalledWith(7, {
      ticker: 'VWRL.L',
      name: 'Vanguard FTSE All-World',
      exchange: 'LSE',
      instrument_type: 'ETF',
      website: 'https://vanguard.example',
    });
  });

  it('deletes the account after confirming and returns to the list', async () => {
    api.removeAccount.mockResolvedValue(undefined);
    renderPage();
    await confirmDelete();
    expect(api.removeAccount).toHaveBeenCalledWith(7);
    expect(await screen.findByRole('heading', { name: 'Accounts list' })).toBeInTheDocument();
  });

  it('shows a failed delete and keeps the account', async () => {
    api.removeAccount.mockRejectedValue(new Error('Cannot delete'));
    renderPage();
    await confirmDelete();
    expect(await screen.findByRole('alert')).toHaveTextContent('Cannot delete');
    expect(screen.getByRole('heading', { name: 'Main ISA' })).toBeInTheDocument();
  });
});
