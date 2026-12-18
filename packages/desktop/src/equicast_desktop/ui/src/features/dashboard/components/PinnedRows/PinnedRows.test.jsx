import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import config from '../../../../config/config.js';
import { useRefreshTick } from '../../../../hooks/useRefreshTick.js';
import { useWatchlistRows } from '../../../../hooks/useWatchlistRows.js';
import { PinnedRows } from './PinnedRows.jsx';

vi.mock('../../../../hooks/useWatchlistRows.js', () => ({ useWatchlistRows: vi.fn() }));
vi.mock('../../../../hooks/useRefreshTick.js', () => ({ useRefreshTick: vi.fn() }));
vi.mock('../../../../charts/price/Sparkline.jsx', () => ({
  Sparkline: ({ label }) => <svg role="img" aria-label={label} />,
}));
vi.mock('../../../../shared/components/InstrumentLabel/InstrumentLabel.jsx', () => ({
  InstrumentIcon: () => null,
}));
vi.mock('../../../../shared/components/PercentCell/PercentCell.jsx', () => ({
  PercentCell: ({ value }) => <td>{`day ${value}`}</td>,
}));
vi.mock('../../../../utils/figures.js', () => ({
  formatFigure: (/** @type {number} */ value, /** @type {string} */ currency) =>
    `${currency} ${value}`,
}));

const list = { id: 7, name: 'Tech', pinned: true };
const reload = vi.fn();

/** @param {string} symbol @param {Record<string, any>} [extra] */
const row = (symbol, extra = {}) => ({
  symbol,
  name: `${symbol} Inc`,
  price: 10,
  currency: 'GBP',
  change_day_pct: 1.5,
  trend: [1, 2],
  ...extra,
});

/** @param {Record<string, any>} state */
function mockRows(state) {
  vi.mocked(useWatchlistRows).mockReturnValue({
    rows: [],
    error: '',
    loading: false,
    reload,
    ...state,
  });
}

const show = () =>
  render(
    <MemoryRouter>
      <PinnedRows list={list} refreshMinutes={3} />
    </MemoryRouter>,
  );

beforeEach(() => {
  reload.mockReset();
  vi.mocked(useRefreshTick).mockReturnValue(0);
});

describe('PinnedRows', () => {
  it('shows a loading note while the rows load', () => {
    mockRows({ loading: true });
    show();
    expect(screen.getByText('Loading Tech…')).toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
  });

  it('offers to add the first holding when the watchlist is empty', () => {
    mockRows({});
    show();
    expect(screen.getByRole('link', { name: 'Add your first holding' })).toHaveAttribute(
      'href',
      '/watchlists/7',
    );
  });

  it('shows an error instead of the empty note', () => {
    mockRows({ error: 'offline' });
    show();
    expect(screen.getByRole('alert')).toHaveTextContent('offline');
    expect(screen.queryByRole('link', { name: 'Add your first holding' })).not.toBeInTheDocument();
  });

  it('lists each instrument with its price, day change and trend', () => {
    mockRows({
      rows: [row('AAA', { base_currency: 'USD', base_price: 12 })],
    });
    show();
    expect(screen.getByRole('table', { name: 'Tech' })).toBeInTheDocument();
    const link = screen.getByRole('link', { name: /AAA/ });
    expect(link).toHaveAttribute('href', `${config.dock.routes.holdings}/AAA`);
    expect(screen.getByText('AAA Inc')).toBeInTheDocument();
    expect(screen.getByText(/GBP 10/)).toBeInTheDocument();
    expect(screen.getByText('USD 12')).toBeInTheDocument();
    expect(screen.getByText('day 1.5')).toBeInTheDocument();
    expect(screen.getByRole('img', { name: 'AAA price over the last year' })).toBeInTheDocument();
  });

  it('leaves out the base price when there is none, and encodes the symbol', () => {
    mockRows({ rows: [row('BRK/B')] });
    show();
    expect(screen.getByRole('link')).toHaveAttribute(
      'href',
      `${config.dock.routes.holdings}/BRK%2FB`,
    );
    expect(screen.queryByText(/USD/)).not.toBeInTheDocument();
  });

  it('shows only the first few rows', () => {
    const limit = config.watchlists.dashboardRows;
    mockRows({ rows: Array.from({ length: limit + 3 }, (_, i) => row(`S${i}`)) });
    show();
    expect(screen.getAllByRole('link')).toHaveLength(limit);
  });

  it('loads the list at the live refresh interval and reloads on each tick', () => {
    mockRows({});
    show();
    expect(useWatchlistRows).toHaveBeenCalledWith(7);
    expect(useRefreshTick).toHaveBeenCalledWith(3, false);
    expect(reload).not.toHaveBeenCalled();
  });

  it('reloads when the refresh tick goes up', () => {
    vi.mocked(useRefreshTick).mockReturnValue(1);
    mockRows({});
    show();
    expect(reload).toHaveBeenCalled();
  });
});
