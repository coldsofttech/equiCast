import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { IsinCard } from './IsinCard.jsx';

const instrument = { symbol: 'VWRL', exchange: 'LSE', name: 'Vanguard FTSE', quote_type: 'ETF' };
const missing = { isin: null, source: null, report_url: 'https://github.com/x/issues/new?a=1' };
const found = { isin: 'IE00B3RBWM25', source: 'community', report_url: null };

/**
 * Answers every GET with the current body; a PUT stores the user's ISIN for later GETs.
 * @param {object} initial
 */
function mockFetch(initial) {
  let current = initial;
  const fetchMock = vi.fn(async (_path, options = {}) => {
    if (options.method === 'PUT') {
      current = { isin: 'IE00B3RBWM25', source: 'user', report_url: null };
      if (JSON.parse(options.body).report) {
        return new Response(JSON.stringify({ ...current, report_url: 'https://github.com/x/new' }));
      }
    }
    return new Response(JSON.stringify(current), { status: 200 });
  });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

describe('IsinCard', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shows the ISIN in a badge and where it came from once opened', async () => {
    mockFetch(found);
    const { container } = render(<IsinCard userId={1} instrument={instrument} />);
    const badge = await screen.findByRole('button', { name: /IE00B3RBWM25/ });
    expect(badge).toHaveAttribute('aria-expanded', 'false');
    await userEvent.click(badge);
    expect(badge).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText(/community list/)).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('warns about a missing ISIN and offers to report it when opened', async () => {
    mockFetch(missing);
    const { container } = render(<IsinCard userId={1} instrument={instrument} />);
    const badge = await screen.findByRole('button', { name: /ISIN missing/ });
    expect(screen.queryByRole('link')).not.toBeInTheDocument();
    await userEvent.click(badge);
    expect(screen.getByRole('link', { name: 'Report it to the community' })).toHaveAttribute(
      'href',
      missing.report_url,
    );
    expect(await axe(container)).toHaveNoViolations();
  });

  it('saves an ISIN the user types', async () => {
    const fetchMock = mockFetch(missing);
    render(<IsinCard userId={1} instrument={instrument} />);
    await userEvent.click(await screen.findByRole('button', { name: /ISIN missing/ }));
    await userEvent.type(screen.getByLabelText('ISIN'), 'ie00b3rbwm25');
    await userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(await screen.findByRole('button', { name: /IE00B3RBWM25/ })).toBeInTheDocument();
    expect(fetchMock.mock.calls.some(([, options]) => options?.method === 'PUT')).toBe(true);
  });

  it('saves and opens a prefilled report with the ISIN', async () => {
    const open = vi.fn(() => ({}));
    vi.stubGlobal('open', open);
    const fetchMock = mockFetch(missing);
    render(<IsinCard userId={1} instrument={instrument} />);
    await userEvent.click(await screen.findByRole('button', { name: /ISIN missing/ }));
    await userEvent.type(screen.getByLabelText('ISIN'), 'ie00b3rbwm25');
    await userEvent.click(screen.getByRole('button', { name: 'Save & report' }));
    expect(await screen.findByRole('button', { name: /IE00B3RBWM25/ })).toBeInTheDocument();
    expect(open).toHaveBeenCalledWith('https://github.com/x/new', '_blank', 'noopener,noreferrer');
    const put = fetchMock.mock.calls.find(([, options]) => options?.method === 'PUT');
    expect(JSON.parse(put?.[1].body)).toMatchObject({ report: true, name: 'Vanguard FTSE' });
  });

  it('keeps a link to the report when the window is blocked', async () => {
    vi.stubGlobal(
      'open',
      vi.fn(() => null),
    );
    mockFetch(missing);
    render(<IsinCard userId={1} instrument={instrument} />);
    await userEvent.click(await screen.findByRole('button', { name: /ISIN missing/ }));
    await userEvent.type(screen.getByLabelText('ISIN'), 'ie00b3rbwm25');
    await userEvent.click(screen.getByRole('button', { name: 'Save & report' }));
    expect(await screen.findByRole('link', { name: /Report it to the community/ })).toHaveAttribute(
      'href',
      'https://github.com/x/new',
    );
  });
});
