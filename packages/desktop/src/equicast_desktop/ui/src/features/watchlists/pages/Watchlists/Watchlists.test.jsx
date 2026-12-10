import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import * as instruments from '../../../../api/instruments/index.js';
import * as api from '../../../../api/watchlists/index.js';
import { Watchlists } from './Watchlists.jsx';

vi.mock('../../../../api/instruments/index.js');
vi.mock('../../../../api/watchlists/index.js');

const list = {
  id: 1,
  name: 'Watchlist',
  description: '',
  is_default: true,
  pinned: false,
  item_count: 2,
};

beforeEach(() => {
  api.listWatchlists.mockResolvedValue([list]);
  api.listBuiltInWatchlists.mockResolvedValue([]);
  api.getWatchlistItems.mockResolvedValue([
    { symbol: 'AAPL', position: 0, note: '' },
    { symbol: 'MSFT', position: 1, note: '' },
  ]);
  api.getWatchlistQuotes.mockResolvedValue([
    { symbol: 'AAPL', name: 'Apple', currency: 'GBP', price: 1 },
    { symbol: 'MSFT', name: 'Microsoft', currency: 'GBP', price: 2 },
  ]);
});

afterEach(() => vi.resetAllMocks());

const open = () =>
  render(
    <MemoryRouter initialEntries={['/watchlists']}>
      <Routes>
        <Route path="/watchlists" element={<Watchlists />} />
      </Routes>
    </MemoryRouter>,
  );

const symbols = () =>
  screen
    .getAllByRole('row')
    .slice(1)
    .map((row) => within(row).getByRole('link').querySelector('strong').textContent);

it('opens the default list with its symbols', async () => {
  open();
  expect(await screen.findByText('Apple')).toBeInTheDocument();
  expect(symbols()).toEqual(['AAPL', 'MSFT']);
});

it('sorts by a column', async () => {
  open();
  await screen.findByText('Apple');
  await userEvent.click(screen.getByRole('button', { name: /^Price/ }));
  expect(symbols()).toEqual(['MSFT', 'AAPL']);
});

it('shows only the instrument, type, price and trend, with a button to remove each', async () => {
  open();
  await screen.findByText('Apple');
  expect(screen.getAllByRole('columnheader').map((th) => th.textContent.trim())).toEqual([
    'Order',
    expect.stringContaining('Instrument'),
    expect.stringContaining('Type'),
    expect.stringContaining('Price'),
    'Trend',
    'Remove',
  ]);
  expect(screen.getByRole('button', { name: 'Remove AAPL' })).toBeInTheDocument();
});

it("reorders with the arrow keys, only in the list's own order", async () => {
  api.reorderWatchlistItems.mockResolvedValue(null);
  open();
  await screen.findByText('Apple');
  screen.getByRole('button', { name: 'Move AAPL' }).focus();
  await userEvent.keyboard('{ArrowDown}');
  expect(symbols()).toEqual(['MSFT', 'AAPL']);
  expect(api.reorderWatchlistItems).toHaveBeenCalledWith(1, ['MSFT', 'AAPL']);
  expect(screen.getByRole('button', { name: 'Move AAPL' })).toHaveFocus();

  const price = screen.getByRole('button', { name: /^Price/ });
  await userEvent.click(price);
  expect(screen.queryByRole('button', { name: 'Move AAPL' })).not.toBeInTheDocument();
  await userEvent.click(price);
  await userEvent.click(price);
  expect(symbols()).toEqual(['MSFT', 'AAPL']);
  expect(screen.getByRole('button', { name: 'Move AAPL' })).toBeInTheDocument();
});

/** Searches for NVDA from the open list and picks it, the API reporting these as skipped. */
async function addNvda(skipped) {
  instruments.searchMarket.mockResolvedValue([{ symbol: 'NVDA', exchange: 'NMS' }]);
  api.addWatchlistItem.mockResolvedValue([{ watchlist_id: 1, symbols: skipped }]);
  open();
  await screen.findByText('Apple');
  await userEvent.click(screen.getByRole('button', { name: 'Add instrument' }));
  await userEvent.type(screen.getByRole('searchbox', { name: /ticker/ }), 'nvidia{Enter}');
  await userEvent.click(await screen.findByRole('button', { name: /NVDA/ }));
}

it('adds an instrument found by searching and closes the search', async () => {
  await addNvda([]);
  expect(api.addWatchlistItem).toHaveBeenCalledWith(1, 'NVDA');
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
});

it('says when the list already has the instrument', async () => {
  await addNvda(['NVDA']);
  expect(await screen.findByRole('alert')).toHaveTextContent('NVDA is already in Watchlist.');
});
