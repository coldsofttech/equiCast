import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { HoldingSearch } from './HoldingSearch.jsx';

const REQUEST = 'https://github.com/x/issues/new?labels=ticker-missing';

/** @param {unknown} found The body returned for the search request. */
function mockApi(found) {
  const urls = /** @type {string[]} */ ([]);
  vi.stubGlobal(
    'fetch',
    vi.fn(async (path) => {
      urls.push(path);
      const body = path.includes('/ticker-request') ? { url: REQUEST } : found;
      return new Response(JSON.stringify(body), { status: 200 });
    }),
  );
  return urls;
}

describe('HoldingSearch', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('lists the instruments it finds', async () => {
    mockApi([
      {
        symbol: 'VWRL.L',
        name: 'Vanguard FTSE All-World',
        exchange: 'LSE',
        instrument_type: 'ETF',
      },
    ]);
    const { container } = render(<HoldingSearch />);

    await userEvent.type(screen.getByLabelText('Search ticker or name'), 'vwrl{Enter}');

    expect(await screen.findByText('VWRL.L')).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /Request this ticker/ })).not.toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('offers to request the ticker on GitHub when nothing is found', async () => {
    const urls = mockApi([]);
    render(<HoldingSearch />);

    await userEvent.type(screen.getByLabelText('Search ticker or name'), 'zzzz{Enter}');

    const link = await screen.findByRole('link', { name: /Request this ticker on GitHub/ });
    expect(link).toHaveAttribute('href', REQUEST);
    expect(link).toHaveAttribute('target', '_blank');
    expect(link).toHaveAttribute('rel', 'noopener noreferrer');
    expect(urls.some((url) => url.includes('/ticker-request?q=zzzz'))).toBe(true);
  });
});
