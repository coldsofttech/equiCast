import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { ScreenerTable } from './ScreenerTable.jsx';
import { typeInfo } from '../../helpers/screenerFilters.js';

vi.mock('../../../../api/watchlists/index.js', () => ({
  listWatchlists: async () => [],
  getWatchlistMemberships: async () => ({}),
}));

const UP = {
  symbol: 'AAPL',
  name: 'Apple Inc.',
  instrument_type: 'EQUITY',
  currency: 'USD',
  price: 200,
  change_percent: 1.5,
  cagr: 12.345,
  trend: [1, 2, 3],
  market_cap_usd: 3e12,
};
const DOWN = {
  symbol: 'XOM',
  name: 'Exxon Mobil',
  instrument_type: 'EQUITY',
  currency: 'USD',
  price: 100,
  change_percent: -0.5,
  cagr: -3,
  trend: [3, 2, 1],
  market_cap_usd: 4e11,
};
const MISSING = {
  symbol: 'NEW',
  name: 'Newly Listed',
  instrument_type: 'EQUITY',
  currency: 'USD',
  price: 10,
  change_percent: null,
  cagr: null,
  trend: [],
  market_cap_usd: 1e9,
};

/** @param {Record<string, any>} [props] */
function setup(props = {}) {
  const onSort = vi.fn();
  const view = render(
    <MemoryRouter>
      <ScreenerTable
        rows={[UP, DOWN]}
        busy={false}
        sort={{ key: 'symbol', ascending: true }}
        info={typeInfo('EQUITY')}
        onSort={onSort}
        {...props}
      />
    </MemoryRouter>,
  );
  return { onSort, ...view };
}

/** The cells of the row for `symbol`. @param {string} symbol */
function cells(symbol) {
  const row = screen.getByText(symbol, { selector: 'strong' }).closest('tr');
  if (!row) throw new Error(`No row for ${symbol}`);
  return within(row).getAllByRole('cell');
}

describe('ScreenerTable', () => {
  it('holds the place of the chart for a security outside the scope', async () => {
    const { container } = setup({ rows: [{ ...MISSING, in_scope: false }] });

    expect(
      screen.getByRole('img', { name: 'NEW is outside your scope, so it has no chart' }),
    ).toBeInTheDocument();
    expect(screen.queryByRole('img', { name: /price over the last year/ })).toBeNull();
    expect(cells('NEW')[1]).toHaveTextContent('$10.00');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('has no accessibility violations', async () => {
    const { container } = setup();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('describes the sorting for screen readers', () => {
    setup({ sort: { key: 'price', ascending: false } });
    expect(
      screen.getByRole('table', { name: 'Screener results, sorted by Price' }),
    ).toBeInTheDocument();
  });

  it('links each instrument to its holding page', () => {
    setup({ rows: [{ ...UP, symbol: 'BRK/B' }] });
    expect(screen.getByRole('link', { name: /BRK\/B/ })).toHaveAttribute(
      'href',
      '/holdings/BRK%2FB',
    );
  });

  it('shows the name, signed day change and growth of a rising instrument', () => {
    setup();
    const [instrument, , change, , growth] = cells('AAPL');
    expect(instrument).toHaveTextContent('Apple Inc.');
    expect(change).toHaveTextContent('+1.50%');
    expect(change).toHaveClass('screener-up');
    expect(growth).toHaveTextContent('+12.35%');
    expect(growth).toHaveClass('screener-up');
  });

  it('shows a falling instrument in the down colour', () => {
    setup();
    const [, , change, , growth] = cells('XOM');
    expect(change).toHaveTextContent('-0.50%');
    expect(change).toHaveClass('screener-down');
    expect(growth).toHaveTextContent('-3.00%');
    expect(growth).toHaveClass('screener-down');
  });

  it('shows a dash where a change or growth is unknown', () => {
    setup({ rows: [MISSING] });
    const [, , change, , growth] = cells('NEW');
    expect(change).toHaveTextContent('—');
    expect(change).not.toHaveClass('screener-up');
    expect(change).not.toHaveClass('screener-down');
    expect(growth).toHaveTextContent('—');
  });

  it('shows the columns the type has', () => {
    setup();
    expect(screen.getAllByRole('columnheader')).toHaveLength(6);
    expect(screen.getByRole('button', { name: /1-year growth/ })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Market cap/ })).toBeInTheDocument();
  });

  it('shows the growth and trend columns for ETFs', () => {
    setup({ info: typeInfo('ETF') });
    expect(screen.getByRole('button', { name: /1-year growth/ })).toBeInTheDocument();
    expect(screen.getByText('1-year trend')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Fund size/ })).toBeInTheDocument();
  });

  it('explains a missing growth when the listing is shorter than the chosen years', () => {
    setup({
      info: typeInfo('ETF'),
      growthYears: 2,
      rows: [{ ...MISSING, trend: [1, 2, 3] }],
    });
    expect(screen.getByText('Listed less than 2 years')).toBeInTheDocument();
  });

  it('leaves out the growth and trend columns for a type without growth', () => {
    setup({ info: { ...typeInfo('INDEX'), growth: false } });
    expect(screen.queryByRole('button', { name: /1-year growth/ })).not.toBeInTheDocument();
    expect(screen.queryByText('1-year trend')).not.toBeInTheDocument();
  });

  it('leaves out the size column for a type without one', () => {
    setup({ info: typeInfo('CURRENCY') });
    expect(screen.queryByRole('button', { name: /Market cap|Fund size/ })).not.toBeInTheDocument();
    expect(screen.getAllByRole('columnheader')).toHaveLength(6);
  });

  it('marks the sorted column and its direction', () => {
    setup({ sort: { key: 'price', ascending: false } });
    expect(screen.getByRole('columnheader', { name: /Price/ })).toHaveAttribute(
      'aria-sort',
      'descending',
    );
    expect(screen.getByRole('columnheader', { name: /Instrument/ })).toHaveAttribute(
      'aria-sort',
      'none',
    );
  });

  it('asks to sort by the clicked column', async () => {
    const { onSort } = setup();
    await userEvent.click(screen.getByRole('button', { name: /Day change/ }));
    expect(onSort).toHaveBeenCalledWith('change');
    await userEvent.click(screen.getByRole('button', { name: /Market cap/ }));
    expect(onSort).toHaveBeenCalledWith('market_cap');
  });

  it('flags the table busy while it reloads', () => {
    const { container } = setup({ busy: true });
    expect(container.querySelector('.screener-table-wrap')).toHaveAttribute('aria-busy', 'true');
  });
});

it('offers to follow each instrument', () => {
  setup();
  expect(screen.getByRole('button', { name: 'Add AAPL to watchlist' })).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Add XOM to watchlist' })).toBeInTheDocument();
});
