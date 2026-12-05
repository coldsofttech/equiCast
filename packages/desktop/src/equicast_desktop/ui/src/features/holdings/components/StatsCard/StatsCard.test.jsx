import { StrictMode } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { StatsCard } from './StatsCard.jsx';

const stats = {
  currency: 'GBP',
  price: 120,
  day: { low: 110, high: 125 },
  year: { low: 90, high: 140 },
  market_cap: 2_000_000_000,
  pe_ratio: 15.5,
  beta: 1.1,
  volatility: 0.2,
  dividend_yield: 0.03,
  dividend_rate: null,
  forward_pe: 14,
  sharpe_ratio: 0.8,
  max_drawdown: -0.25,
};

/** @param {object} body */
function mockStats(body) {
  const fetchMock = vi.fn(async () => new Response(JSON.stringify(body), { status: 200 }));
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

/** @param {{ symbol?: string, type?: string }} [props] */
function renderCard({ symbol = 'VWRL', type = 'ETF' } = {}) {
  return render(
    <StrictMode>
      <StatsCard symbol={symbol} type={type} />
    </StrictMode>,
  );
}

/**
 * The text shown beside a label in the key-figures list.
 * @param {string} label
 */
function rowValue(label) {
  return screen.getByText(label, { selector: 'dt' }).nextElementSibling;
}

describe('StatsCard', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shows the ranges and key figures once loaded', async () => {
    mockStats(stats);
    const { container } = renderCard();
    expect(screen.getByRole('status')).toHaveTextContent('Loading stats');
    expect(await screen.findByRole('img', { name: /^1 day: low/ })).toBeInTheDocument();
    expect(screen.getByRole('img', { name: /^52 weeks: low/ })).toBeInTheDocument();
    expect(rowValue('Market cap')).toHaveTextContent(/£2\s?(B|bn)/);
    expect(rowValue('P/E ratio')).toHaveTextContent('15.50');
    expect(rowValue('Beta')).toHaveTextContent('1.10');
    expect(rowValue('Volatility')).toHaveTextContent('20.0%');
    expect(rowValue('Dividend yield')).toHaveTextContent('3.00%');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('leaves out figures the provider has no value for', async () => {
    mockStats(stats);
    renderCard();
    await screen.findByText('Market cap');
    expect(screen.queryByText('Dividend rate')).not.toBeInTheDocument();
    expect(screen.queryByText('Payout ratio')).not.toBeInTheDocument();
  });

  it('expands to metric groups and switches between them', async () => {
    mockStats(stats);
    renderCard();
    const toggle = await screen.findByRole('button', { name: 'See all' });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    await userEvent.click(toggle);
    expect(screen.getByRole('button', { name: 'Show less' })).toHaveAttribute(
      'aria-expanded',
      'true',
    );

    const groups = within(screen.getByRole('group', { name: 'Metric group' }));
    expect(groups.getByRole('button', { name: 'Valuation' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
    expect(screen.getByText('Forward P/E')).toBeInTheDocument();
    // Only groups with at least one value get a tab.
    expect(groups.queryByRole('button', { name: 'Leverage' })).not.toBeInTheDocument();

    await userEvent.click(groups.getByRole('button', { name: 'Risk' }));
    expect(groups.getByRole('button', { name: 'Risk' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText('Sharpe ratio')).toBeInTheDocument();
    expect(screen.queryByText('Forward P/E')).not.toBeInTheDocument();
  });

  it('shows only market cap and risk figures for a cryptocurrency', async () => {
    mockStats(stats);
    renderCard({ symbol: 'BTC-USD', type: 'CRYPTOCURRENCY' });
    await screen.findByText('Market cap');
    expect(screen.queryByText('P/E ratio')).not.toBeInTheDocument();
    expect(screen.queryByText('Dividend yield')).not.toBeInTheDocument();
    const groups = within(screen.getByRole('group', { name: 'Metric group' }));
    expect(groups.getAllByRole('button').map((button) => button.textContent)).toEqual(['Risk']);
  });

  it('shows an error when the stats cannot be loaded', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('{}', { status: 500 })),
    );
    renderCard();
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });

  it('starts again when the symbol changes', async () => {
    const fetchMock = mockStats(stats);
    const { rerender } = renderCard();
    await userEvent.click(await screen.findByRole('button', { name: 'See all' }));
    await userEvent.click(screen.getByRole('button', { name: 'Risk' }));
    fetchMock.mockImplementation(
      async () => new Response(JSON.stringify({ ...stats, beta: 2 }), { status: 200 }),
    );
    rerender(
      <StrictMode>
        <StatsCard symbol="SGLN" type="ETF" />
      </StrictMode>,
    );
    expect(screen.getByRole('status')).toBeInTheDocument();
    expect(await screen.findByRole('button', { name: 'See all' })).toHaveAttribute(
      'aria-expanded',
      'false',
    );
    expect(rowValue('Beta')).toHaveTextContent('2.00');
    expect(screen.getByRole('button', { name: 'Valuation' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
  });
});
