import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { ScreenerResults } from './ScreenerResults.jsx';
import { PAGE_SIZE, typeInfo } from '../../helpers/screenerFilters.js';

const ROWS = [
  {
    symbol: 'AAPL',
    name: 'Apple Inc.',
    instrument_type: 'EQUITY',
    currency: 'USD',
    price: 200,
    change_percent: 1.5,
    cagr: 12.345,
    trend: [1, 2, 3],
    market_cap_usd: 3e12,
  },
  {
    symbol: 'XOM',
    name: 'Exxon Mobil',
    instrument_type: 'EQUITY',
    currency: 'USD',
    price: 100,
    change_percent: -0.5,
    cagr: null,
    trend: [],
    market_cap_usd: 4e11,
  },
];

/** @param {Record<string, any>} [props] */
function setup(props = {}) {
  const handlers = {
    onChange: vi.fn(),
    onReset: vi.fn(),
    onSort: vi.fn(),
    onPage: vi.fn(),
  };
  const view = render(
    <MemoryRouter>
      <ScreenerResults
        chips={[]}
        rows={ROWS}
        total={ROWS.length}
        error={null}
        busy={false}
        requestUrl={null}
        downloading={false}
        sort={{ key: 'symbol', ascending: true }}
        info={typeInfo('EQUITY')}
        page={0}
        {...handlers}
        {...props}
      />
    </MemoryRouter>,
  );
  return { ...handlers, ...view };
}

describe('ScreenerResults', () => {
  it('shows the matches in a table and has no accessibility violations', async () => {
    const { container } = setup();
    expect(screen.getByRole('table')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /AAPL/ })).toHaveAttribute('href', '/holdings/AAPL');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows no filter chips when none are in use', () => {
    setup();
    expect(screen.queryByRole('list', { name: 'Active filters' })).not.toBeInTheDocument();
  });

  it('removes one filter from its chip and clears them all', async () => {
    const chips = [
      { field: 'region', label: 'Region: Canada' },
      { field: 'priceMin', label: 'Price from 5' },
    ];
    const { onChange, onReset } = setup({ chips });
    await userEvent.click(screen.getByRole('button', { name: 'Remove filter Price from 5' }));
    expect(onChange).toHaveBeenCalledWith('priceMin', '');
    await userEvent.click(screen.getByRole('button', { name: 'Clear all' }));
    expect(onReset).toHaveBeenCalledTimes(1);
  });

  it('shows an error', () => {
    setup({ error: 'The API is down' });
    expect(screen.getByRole('alert')).toHaveTextContent('The API is down');
  });

  it('explains an empty result and offers a reset', async () => {
    const { onReset } = setup({ rows: [], total: 0 });
    expect(screen.getByText('No matches')).toBeInTheDocument();
    expect(screen.getByText(/Try loosening a filter/)).toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Reset filters' }));
    expect(onReset).toHaveBeenCalledTimes(1);
  });

  it('says the data is still arriving while it downloads', () => {
    setup({ rows: [], total: 0, downloading: true });
    expect(screen.getByText(/still being downloaded/)).toBeInTheDocument();
  });

  it('offers to request a missing ticker only when there are no matches', () => {
    const requestUrl = 'https://github.com/example/issues/new';
    const { unmount } = setup({ rows: [], total: 0, requestUrl });
    const link = screen.getByRole('link', { name: /Request this ticker on GitHub/ });
    expect(link).toHaveAttribute('href', requestUrl);
    expect(link).toHaveAttribute('rel', 'noopener noreferrer');
    unmount();

    setup({ requestUrl });
    expect(screen.queryByRole('link', { name: /Request this ticker/ })).not.toBeInTheDocument();
  });

  it('shows neither the empty state nor the table while loading or after an error', () => {
    const { unmount } = setup({ rows: [], total: 0, busy: true });
    expect(screen.queryByText('No matches')).not.toBeInTheDocument();
    unmount();

    setup({ rows: [], total: 0, error: 'Failed' });
    expect(screen.queryByText('No matches')).not.toBeInTheDocument();
  });

  it('has no pager when everything fits on one page', () => {
    setup({ total: PAGE_SIZE });
    expect(screen.queryByRole('navigation', { name: 'Pages' })).not.toBeInTheDocument();
  });

  it('pages forwards and backwards', async () => {
    const total = PAGE_SIZE * 3;
    const { onPage, rerender } = setup({ total, page: 0 });
    expect(screen.getByText('Page 1 of 3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Previous' })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(onPage).toHaveBeenLastCalledWith(1);

    rerender(
      <MemoryRouter>
        <ScreenerResults
          chips={[]}
          rows={ROWS}
          total={total}
          sort={{ key: 'symbol', ascending: true }}
          info={typeInfo('EQUITY')}
          page={2}
          onChange={vi.fn()}
          onReset={vi.fn()}
          onSort={vi.fn()}
          onPage={onPage}
        />
      </MemoryRouter>,
    );
    expect(screen.getByText('Page 3 of 3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: 'Previous' }));
    expect(onPage).toHaveBeenLastCalledWith(1);
  });
});
