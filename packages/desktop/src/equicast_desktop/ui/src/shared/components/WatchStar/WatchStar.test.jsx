import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axe } from 'vitest-axe';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import * as api from '../../../api/watchlists/index.js';
import { WatchStar } from './WatchStar.jsx';

vi.mock('../../../api/watchlists/index.js');

const lists = [
  { id: 1, name: 'Watchlist', is_default: true },
  { id: 2, name: 'Tech', is_default: false },
];
let memberships = {};

beforeEach(() => {
  memberships = {};
  api.listWatchlists.mockResolvedValue(lists);
  api.getWatchlistMemberships.mockImplementation(async () => ({ ...memberships }));
  api.addToDefaultWatchlist.mockImplementation(async (symbol) => {
    memberships = { [symbol]: [1] };
  });
  api.addWatchlistItem.mockImplementation(async (id, symbol) => {
    memberships = { [symbol]: [...(memberships.AAPL ?? []), id] };
  });
  api.removeWatchlistItems.mockImplementation(async () => {
    memberships = {};
  });
  api.createWatchlist.mockResolvedValue({ id: 3 });
});

afterEach(() => vi.resetAllMocks());

const press = async (name) => {
  const button = await screen.findByRole('button', { name });
  await vi.waitFor(() => expect(button).toBeEnabled());
  await userEvent.click(button);
};

it('adds to the default list and offers the others', async () => {
  render(<WatchStar symbol="AAPL" />);
  await press('Add AAPL to watchlist');
  expect(api.addToDefaultWatchlist).toHaveBeenCalledWith('AAPL');
  expect(screen.getByRole('checkbox', { name: /Watchlist/ })).toBeChecked();
  await userEvent.click(screen.getByRole('checkbox', { name: 'Tech' }));
  expect(api.addWatchlistItem).toHaveBeenCalledWith(2, 'AAPL');
});

it('only opens the choice for an instrument already followed, and can remove it', async () => {
  memberships = { AAPL: [1] };
  render(<WatchStar symbol="AAPL" />);
  await press('Choose watchlists for AAPL');
  expect(api.addToDefaultWatchlist).not.toHaveBeenCalled();
  await userEvent.click(screen.getByRole('checkbox', { name: /Watchlist/ }));
  expect(api.removeWatchlistItems).toHaveBeenCalledWith(1, ['AAPL']);
});

it('answers Ctrl+D only where it is the page instrument', async () => {
  const { unmount } = render(<WatchStar symbol="AAPL" />);
  const enabled = () => vi.waitFor(() => expect(screen.getByRole('button')).toBeEnabled());
  await enabled();
  await userEvent.keyboard('{Control>}d{/Control}');
  expect(api.addToDefaultWatchlist).not.toHaveBeenCalled();
  unmount();

  render(<WatchStar symbol="AAPL" page />);
  await enabled();
  expect(screen.getByRole('button')).toHaveTextContent('Watch');
  await userEvent.keyboard('{Control>}d{/Control}');
  expect(api.addToDefaultWatchlist).toHaveBeenCalledWith('AAPL');
  expect(await screen.findByRole('dialog')).toBeInTheDocument();
});

it('creates a list and adds to it', async () => {
  memberships = { AAPL: [1] };
  render(<WatchStar symbol="AAPL" />);
  await press('Choose watchlists for AAPL');
  await userEvent.type(screen.getByLabelText('Find or create a watchlist'), 'Banks{Enter}');
  expect(api.createWatchlist).toHaveBeenCalledWith({ name: 'Banks' });
  expect(api.addWatchlistItem).toHaveBeenCalledWith(3, 'AAPL');
});

it('keeps two stars for the same instrument in step', async () => {
  render(
    <>
      <WatchStar symbol="AAPL" />
      <WatchStar symbol="AAPL" />
    </>,
  );
  await vi.waitFor(() =>
    expect(screen.getAllByRole('button', { name: 'Add AAPL to watchlist' })[0]).toBeEnabled(),
  );
  await userEvent.click(screen.getAllByRole('button', { name: 'Add AAPL to watchlist' })[0]);
  expect(
    screen.getAllByRole('button', { name: 'Choose watchlists for AAPL', hidden: true }),
  ).toHaveLength(2);
});

it('has no accessibility violations with the choice open', async () => {
  memberships = { AAPL: [1] };
  render(<WatchStar symbol="AAPL" />);
  await press('Choose watchlists for AAPL');
  expect(await axe(document.body, { rules: { region: { enabled: false } } })).toHaveNoViolations();
});

it('narrows the lists as you type, and closes on Escape', async () => {
  memberships = { AAPL: [1] };
  render(<WatchStar symbol="AAPL" />);
  await press('Choose watchlists for AAPL');
  await userEvent.keyboard('tec');
  expect(screen.getAllByRole('checkbox')).toEqual([screen.getByRole('checkbox', { name: 'Tech' })]);
  await userEvent.keyboard('{Escape}');
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Choose watchlists for AAPL' })).toHaveFocus();
});
