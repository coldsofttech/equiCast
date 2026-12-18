import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import * as api from '../../../../api/accounts/index.js';
import { ImportTransactions } from './ImportTransactions.jsx';
import { defaultPageSize } from '../../../../utils/pageSize.js';

vi.mock('../../../../api/accounts/index.js', () => ({
  listAccounts: vi.fn(),
  listImportRuns: vi.fn(),
  listImportRunHoldings: vi.fn(),
  listImportRunTrades: vi.fn(),
}));
vi.mock('../../hooks/useInstrumentDetails.js', () => ({ useInstrumentDetails: () => ({}) }));
vi.mock('../ImportTables/ImportTables.jsx', () => ({
  HoldingTable: ({ holdings }) => <div>{`holdings: ${holdings.length}`}</div>,
  TradeTable: ({ trades }) => <div>{`trades: ${trades.length}`}</div>,
}));
vi.mock('../../../../utils/format.js', () => ({
  formatPrice: (/** @type {number} */ value, /** @type {string} */ currency) =>
    `${currency} ${value}`,
}));

const run = (/** @type {number} */ id) => ({
  id,
  account_id: 1,
  source: 'generic',
  created_at: '2024-03-04T10:00:00Z',
  holdings_count: 2,
  trades_count: 5,
  total_value: 100 * id,
});

/** @param {number} [total] @param {any[]} [items] */
const runs = (total = 1, items = [run(1)]) => ({ items, total });

/** @param {Record<string, any>} [props] */
const show = (props = {}) =>
  render(
    <MemoryRouter>
      <ImportTransactions user={{ id: 1, currency: 'GBP' }} onImport={vi.fn()} {...props} />
    </MemoryRouter>,
  );

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.listAccounts).mockResolvedValue([{ id: 1, name: 'ISA' }]);
  vi.mocked(api.listImportRuns).mockResolvedValue(/** @type {any} */ (runs()));
  vi.mocked(api.listImportRunHoldings).mockResolvedValue([{ ticker: 'AAPL' }]);
  vi.mocked(api.listImportRunTrades).mockResolvedValue([{ ticker: 'AAPL', quantity: 1 }]);
});

describe('ImportTransactions', () => {
  it('lists each import with its account and figures', async () => {
    show();
    expect(await screen.findByRole('link', { name: 'ISA' })).toHaveAttribute('href', '/accounts/1');
    expect(screen.getByText('GBP 100')).toBeInTheDocument();
    const row = screen.getByRole('link', { name: 'ISA' }).closest('tr');
    expect(within(/** @type {HTMLElement} */ (row)).getByText('5')).toBeInTheDocument();
  });

  it('asks the API for the newest first, a page at a time', async () => {
    show();
    await screen.findByRole('link', { name: 'ISA' });
    expect(api.listImportRuns).toHaveBeenCalledWith({
      sort: 'created_at',
      descending: true,
      limit: defaultPageSize(),
      offset: 0,
    });
  });

  it('names an account it cannot find', async () => {
    vi.mocked(api.listAccounts).mockRejectedValue(new Error('offline'));
    show();
    expect(await screen.findByRole('link', { name: 'Account 1' })).toBeInTheDocument();
  });

  it('offers to import when there are no imports', async () => {
    vi.mocked(api.listImportRuns).mockResolvedValue(/** @type {any} */ (runs(0, [])));
    const onImport = vi.fn();
    show({ onImport });
    await userEvent.click(await screen.findByRole('button', { name: 'Import a file' }));
    expect(onImport).toHaveBeenCalledOnce();
  });

  it('shows the error of a failed load', async () => {
    vi.mocked(api.listImportRuns).mockRejectedValue(new Error('boom'));
    show();
    expect(await screen.findByRole('alert')).toHaveTextContent('boom');
  });

  it('opens an import to its holdings, then its trades', async () => {
    show();
    await userEvent.click(await screen.findByRole('button', { name: /2024|2023/ }));
    expect(await screen.findByText('holdings: 1')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('tab', { name: 'Trades' }));
    expect(await screen.findByText('trades: 1')).toBeInTheDocument();
    expect(api.listImportRunTrades).toHaveBeenCalledWith(1);
  });

  it('says when an import has no holdings', async () => {
    vi.mocked(api.listImportRunHoldings).mockResolvedValue([]);
    show();
    await userEvent.click(await screen.findByRole('button', { name: /2024|2023/ }));
    expect(await screen.findByText('No holdings.')).toBeInTheDocument();
  });

  it('shows the error of a failed detail load', async () => {
    vi.mocked(api.listImportRunHoldings).mockRejectedValue(new Error('no detail'));
    show();
    await userEvent.click(await screen.findByRole('button', { name: /2024|2023/ }));
    expect(await screen.findByRole('alert')).toHaveTextContent('no detail');
  });

  it('pages through many imports', async () => {
    vi.mocked(api.listImportRuns).mockResolvedValue(
      /** @type {any} */ (runs(6 * defaultPageSize())),
    );
    show();
    expect(await screen.findByText('Page 1 of 6')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Previous' })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(await screen.findByText('Page 2 of 6')).toBeInTheDocument();
    expect(api.listImportRuns).toHaveBeenLastCalledWith(
      expect.objectContaining({ offset: defaultPageSize() }),
    );
  });

  it('sorts by a column and starts again from the first page', async () => {
    show();
    await screen.findByRole('link', { name: 'ISA' });
    await userEvent.click(screen.getByRole('button', { name: /Total value/ }));
    expect(api.listImportRuns).toHaveBeenLastCalledWith(
      expect.objectContaining({ sort: 'total_value', descending: true, offset: 0 }),
    );
  });
});
