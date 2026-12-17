import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AccountInfo } from './AccountInfo.jsx';

const api = vi.hoisted(() => ({
  getAccountInfo: vi.fn(),
  getAccountMetrics: vi.fn(),
  getAccountMetricDetails: vi.fn(),
  removeAccount: vi.fn(),
}));
// Whatever a test does not set up stays pending, so nothing else loads.
vi.mock('../../../../api/accounts/index.js', async (importOriginal) => ({
  ...Object.fromEntries(
    Object.keys(await importOriginal()).map((name) => [name, () => new Promise(() => {})]),
  ),
  ...api,
}));

const info = {
  id: 7,
  name: 'Main ISA',
  description: 'Tax free',
  account_type: 'ISA',
  vendor: 'Vanguard',
  icon: null,
};
const metrics = {
  value: 240,
  invested: 200,
  profit: 40,
  profit_pct: 20,
  holdings_count: 3,
  income: 0,
  unpriced_count: 0,
};
const details = {
  pies_count: 1,
  direct_count: 2,
  best: { name: 'AAPL', pct: 20 },
  worst: null,
  best_pie: null,
  worst_pie: null,
  top_weight: null,
  realised: 5,
  unrealised: 40,
  unpriced_count: 0,
};

const renderPage = () =>
  render(
    <MemoryRouter initialEntries={['/accounts/7']}>
      <Routes>
        <Route path="/accounts/:accountId" element={<AccountInfo user={{ currency: 'GBP' }} />} />
        <Route path="/accounts" element={<p>Accounts list</p>} />
      </Routes>
    </MemoryRouter>,
  );

beforeEach(() => {
  for (const fn of Object.values(api)) fn.mockReset();
  api.getAccountInfo.mockResolvedValue(info);
  api.getAccountMetrics.mockResolvedValue(metrics);
  api.getAccountMetricDetails.mockResolvedValue(details);
});

describe('AccountInfo', () => {
  it('asks for the details, the figures and the highlights at once', async () => {
    renderPage();
    expect(api.getAccountInfo).toHaveBeenCalledWith(7);
    expect(api.getAccountMetrics).toHaveBeenCalledWith(7);
    expect(api.getAccountMetricDetails).toHaveBeenCalledWith(7);
    expect(await screen.findByRole('heading', { name: 'Main ISA' })).toBeInTheDocument();
  });

  it('shows the details, the action buttons, the figures and the highlights', async () => {
    renderPage();
    expect(await screen.findByText('Tax free')).toBeInTheDocument();
    for (const name of ['Import holdings', 'Delete account', 'Edit account']) {
      expect(screen.getByRole('button', { name })).toBeInTheDocument();
    }
    expect(await screen.findByText('Invested')).toBeInTheDocument();
    expect(screen.getByText('£240.00')).toBeInTheDocument();
    expect(await screen.findByLabelText('Account highlights')).toBeInTheDocument();
  });

  it('shows skeletons for the figures and the highlights until they answer', async () => {
    api.getAccountMetrics.mockImplementation(() => new Promise(() => {}));
    api.getAccountMetricDetails.mockImplementation(() => new Promise(() => {}));
    renderPage();
    expect(await screen.findByText('Loading figures…')).toBeInTheDocument();
    expect(screen.getByText('Loading highlights…')).toBeInTheDocument();
  });

  it('deletes the account after confirming and goes back to the list', async () => {
    api.removeAccount.mockResolvedValue(undefined);
    renderPage();
    await userEvent.click(await screen.findByRole('button', { name: 'Delete account' }));
    const buttons = await screen.findAllByRole('button', { name: 'Delete account' });
    await userEvent.click(buttons[buttons.length - 1]);
    await waitFor(() => expect(api.removeAccount).toHaveBeenCalledWith(7));
    expect(await screen.findByText('Accounts list')).toBeInTheDocument();
  });

  it('shows the error with a way back', async () => {
    api.getAccountInfo.mockImplementation(() => Promise.reject(new Error('No such account.')));
    renderPage();
    expect(await screen.findByRole('alert')).toHaveTextContent('No such account.');
    expect(screen.getByRole('link', { name: 'Back to accounts' })).toBeInTheDocument();
  });
});
