import { StrictMode } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { FundHoldingsCard } from './FundHoldingsCard.jsx';

const FULL = {
  top_holdings: [
    { symbol: 'AAPL', name: 'Apple Inc', weight: 7.7 },
    { symbol: '', name: 'Unlisted Co', weight: 2.3 },
  ],
  sector_weights: [{ sector: 'Technology', weight: 38.3 }],
  asset_allocation: { stocks: 99.9, bonds: 0, cash: 0.1, other: 0 },
  as_of: null,
};
const EMPTY = { top_holdings: [], sector_weights: [], asset_allocation: null, as_of: null };

/**
 * @param {object} body
 * @param {number} [status]
 */
function renderCard(body, status = 200) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(JSON.stringify(body), { status })),
  );
  return render(
    <StrictMode>
      <FundHoldingsCard symbol="VOO" />
    </StrictMode>,
  );
}

describe('FundHoldingsCard', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shows holdings, their total, sectors and the allocation', async () => {
    const { container } = renderCard(FULL);
    expect(await screen.findByText('Top 2 = 10.0% of fund')).toBeInTheDocument();
    expect(screen.getByText('AAPL').tagName).toBe('STRONG');
    expect(screen.queryByRole('link')).not.toBeInTheDocument();
    expect(screen.getByText('Technology')).toBeInTheDocument();
    expect(screen.getByRole('list', { name: 'Asset allocation' })).toHaveTextContent('Stocks');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('switches between holdings and sectors', async () => {
    renderCard(FULL);
    const sectors = await screen.findByRole('button', { name: 'Sector weights' });
    await userEvent.click(sectors);
    expect(sectors).toHaveAttribute('aria-pressed', 'true');
  });

  it('shows only the allocation for a bond fund', async () => {
    renderCard({ ...EMPTY, asset_allocation: { stocks: 0, bonds: 98, cash: 2, other: 0 } });
    expect(await screen.findByText('Bonds')).toBeInTheDocument();
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
  });

  it('shows no card when there is no data', async () => {
    const { container } = renderCard(EMPTY);
    await vi.waitFor(() => expect(container).toBeEmptyDOMElement());
  });

  it('reports a failure', async () => {
    renderCard({ detail: 'vendor down' }, 502);
    expect(await screen.findByRole('alert')).toBeInTheDocument();
  });
});
