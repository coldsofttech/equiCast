import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import config from '../../../../config/config.js';
import { PinnedWatchlist } from './PinnedWatchlist.jsx';

const LISTS = [
  { id: 1, name: 'Tech', pinned: true },
  { id: 2, name: 'Income', pinned: true },
  { id: 3, name: 'Other', pinned: false },
];
const SYMBOLS = ['AAA', 'BBB', 'CCC', 'DDD', 'EEE', 'FFF'];

/** @param {object[]} lists */
function mockApi(lists) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {
      const path = String(url);
      let body = lists;
      if (path.endsWith('/items')) {
        body = SYMBOLS.map((symbol, position) => ({ symbol, position, note: '' }));
      } else if (path.endsWith('/quotes')) {
        body = [{ symbol: 'AAA', price: 10, currency: 'GBP', change_day_pct: 1.5 }];
      }
      return new Response(JSON.stringify(body), { status: 200 });
    }),
  );
}

const renderCard = () =>
  render(
    <MemoryRouter>
      <PinnedWatchlist />
    </MemoryRouter>,
  );

describe('PinnedWatchlist', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    localStorage.clear();
  });

  it('shows the first rows of the first pinned list and links to it', async () => {
    mockApi(LISTS);
    const { container } = renderCard();

    expect(await screen.findByRole('table', { name: 'Tech' })).toBeInTheDocument();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
    expect(screen.getAllByRole('row')).toHaveLength(config.watchlists.dashboardRows + 1);
    expect(screen.queryByText('FFF')).not.toBeInTheDocument();
    expect(screen.getByRole('tab', { name: 'Tech', selected: true })).toBeInTheDocument();
    expect(screen.queryByRole('tab', { name: 'Other' })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Watchlist' })).toHaveAttribute(
      'href',
      '/watchlists/1',
    );
    expect((await axe(container)).violations).toEqual([]);
  });

  it('remembers the list chosen', async () => {
    mockApi(LISTS);
    const { unmount } = renderCard();
    await userEvent.click(await screen.findByRole('tab', { name: 'Income' }));
    unmount();
    renderCard();

    expect(await screen.findByRole('table', { name: 'Income' })).toBeInTheDocument();
  });

  it.each([
    [[], 'No watchlists yet'],
    [[LISTS[2]], 'No pinned watchlist'],
  ])('prompts when nothing is pinned', async (lists, title) => {
    mockApi(lists);
    renderCard();

    expect(await screen.findByText(title)).toBeInTheDocument();
  });
});
