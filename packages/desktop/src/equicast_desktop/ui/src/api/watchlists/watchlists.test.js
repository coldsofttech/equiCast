import { afterEach, expect, it, vi } from 'vitest';
import {
  addWatchlistItem,
  deleteWatchlist,
  setWatchlistNote,
  setWatchlistPinned,
} from './index.js';
import { request } from '../core/api.js';

vi.mock('../core/api.js', () => ({ request: vi.fn() }));

afterEach(() => vi.clearAllMocks());

it('confirms a deletion, as the page has already asked', () => {
  deleteWatchlist(3);
  expect(request).toHaveBeenCalledWith('/users/me/watchlists/3?confirm=true', {
    method: 'DELETE',
  });
});

it('pins with PUT and unpins with DELETE', () => {
  setWatchlistPinned(3, true);
  setWatchlistPinned(3, false);
  expect(request.mock.calls.map(([, options]) => options.method)).toEqual(['PUT', 'DELETE']);
});

it('encodes the symbol in the path', () => {
  setWatchlistNote(3, '^GSPC', 'Index');
  expect(request).toHaveBeenCalledWith('/users/me/watchlists/3/items/%5EGSPC', {
    method: 'PATCH',
    body: '{"note":"Index"}',
  });
});

it('adds a symbol to the one list named', () => {
  addWatchlistItem(3, 'AAPL');
  expect(request).toHaveBeenCalledWith('/users/me/watchlists/items', {
    method: 'POST',
    body: '{"symbols":["AAPL"],"watchlist_ids":[3]}',
  });
});
