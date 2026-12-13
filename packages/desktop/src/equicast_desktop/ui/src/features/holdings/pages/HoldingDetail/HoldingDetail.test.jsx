import { StrictMode } from 'react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { HoldingDetail } from './HoldingDetail.jsx';

const api = vi.hoisted(() => ({
  getInstrument: vi.fn(),
  getMarketStatus: vi.fn(),
  getStats: vi.fn(),
  useLiveQuote: vi.fn(),
}));
vi.mock('../../../../api/instruments/index.js', () => api);

// The cards fetch their own data and have their own tests; stub them to keep this test on the page.
// vi.mock calls are hoisted above the file, so the helper has to be hoisted with them.
const { stub } = vi.hoisted(() => ({
  /** @param {string} name */
  stub: (name) => ({
    /** @param {{ symbol?: string }} props */
    [name]: (props) => <div data-testid={name}>{props.symbol}</div>,
  }),
}));
vi.mock('../../../../shared/components/WatchStar/WatchStar.jsx', () => ({
  WatchStar: ({ symbol }) => <button type="button">Follow {symbol}</button>,
}));
vi.mock('../../../../charts/cagr/CagrCard.jsx', () => stub('CagrCard'));
vi.mock('../../../../charts/price/PriceChart.jsx', () => stub('PriceChart'));
vi.mock('../../../../charts/dividends/DividendsCard.jsx', () => stub('DividendsCard'));
vi.mock('../../../../charts/pressure/PressureCard.jsx', () => stub('PressureCard'));
vi.mock('../../components/AboutCard/AboutCard.jsx', () => stub('AboutCard'));
vi.mock('../../components/FundHoldingsCard/FundHoldingsCard.jsx', () => stub('FundHoldingsCard'));
vi.mock('../../components/NewsCard/NewsCard.jsx', () => stub('NewsCard'));
vi.mock('../../components/StatsCard/StatsCard.jsx', () => stub('StatsCard'));
vi.mock('../../components/LivePrice/LivePrice.jsx', () => stub('LivePrice'));
vi.mock('../../components/IsinCard/IsinCard.jsx', () => stub('IsinCard'));

const instrument = {
  symbol: 'VWRL.L',
  name: 'Vanguard FTSE All-World',
  exchange: 'LSE',
  quote_type: 'ETF',
  icon_url: null,
};

/** @param {{ user?: { id: number } | null, path?: string }} [options] */
function renderPage({ user = { id: 1 }, path = '/holdings/VWRL.L' } = {}) {
  return render(
    <StrictMode>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/holdings/:symbol" element={<HoldingDetail user={user} />} />
        </Routes>
      </MemoryRouter>
    </StrictMode>,
  );
}

describe('HoldingDetail', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        observe() {}
        disconnect() {}
      },
    );
    api.getInstrument.mockResolvedValue(instrument);
    api.getMarketStatus.mockResolvedValue({ open: true });
    api.useLiveQuote.mockReturnValue(null);
    api.getStats.mockResolvedValue({ risk: null });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.clearAllMocks();
  });

  it('shows the risk chip among the heading badges', async () => {
    api.getStats.mockResolvedValue({ risk: { level: 5, name: 'Elevated' } });
    renderPage();
    const chip = await screen.findByRole('button', { name: /Risk: Elevated/ });
    expect(chip.closest('.holding-badges')).not.toBeNull();
  });

  it('shows a loading state until the instrument arrives', async () => {
    renderPage();
    expect(screen.getByRole('status')).toHaveTextContent('Loading VWRL.L');
    expect(await screen.findByRole('heading', { level: 1 })).toBeInTheDocument();
  });

  it('shows the name, symbol, badges and market status', async () => {
    const { container } = renderPage();
    expect(
      await screen.findByRole('heading', { level: 1, name: 'Vanguard FTSE All-World' }),
    ).toBeInTheDocument();
    expect(screen.getByText('LSE')).toBeInTheDocument();
    expect(screen.getByText('ETF')).toBeInTheDocument();
    expect(await screen.findByText('Market open')).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('offers to follow the instrument', async () => {
    renderPage();
    expect(await screen.findByRole('button', { name: 'Follow VWRL.L' })).toBeInTheDocument();
  });

  it('shows the market as closed', async () => {
    api.getMarketStatus.mockResolvedValue({ open: false });
    renderPage();
    expect(await screen.findByText('Market closed')).toBeInTheDocument();
  });

  it('hides market status when it cannot be fetched', async () => {
    api.getMarketStatus.mockRejectedValue(new Error('down'));
    renderPage();
    await screen.findByRole('heading', { level: 1 });
    expect(screen.queryByText(/Market (open|closed)/)).not.toBeInTheDocument();
  });

  it('shows the error when the instrument cannot be loaded', async () => {
    api.getInstrument.mockRejectedValue(new Error('Instrument not found'));
    renderPage();
    expect(await screen.findByRole('alert')).toHaveTextContent('Instrument not found');
  });

  it('shows the cards for the symbol', async () => {
    renderPage();
    await screen.findByRole('heading', { level: 1 });
    for (const id of ['PriceChart', 'NewsCard', 'CagrCard', 'StatsCard', 'AboutCard']) {
      expect(screen.getByTestId(id)).toHaveTextContent('VWRL.L');
    }
    expect(screen.getByTestId('IsinCard')).toBeInTheDocument();
  });

  it.each(['ETF', 'MUTUALFUND'])('shows fund holdings for a %s', async (type) => {
    api.getInstrument.mockResolvedValue({ ...instrument, quote_type: type });
    renderPage();
    expect(await screen.findByTestId('FundHoldingsCard')).toHaveTextContent('VWRL.L');
  });

  it('has no fund holdings for a share', async () => {
    api.getInstrument.mockResolvedValue({ ...instrument, quote_type: 'EQUITY' });
    renderPage();
    await screen.findByRole('heading', { level: 1 });
    expect(screen.queryByTestId('FundHoldingsCard')).not.toBeInTheDocument();
  });

  it('leaves out the ISIN card without a user', async () => {
    renderPage({ user: null });
    await screen.findByRole('heading', { level: 1 });
    expect(screen.queryByTestId('IsinCard')).not.toBeInTheDocument();
  });

  it('leaves out dividends and pressure for an index', async () => {
    api.getInstrument.mockResolvedValue({ ...instrument, quote_type: 'INDEX' });
    renderPage();
    await screen.findByRole('heading', { level: 1 });
    expect(screen.queryByTestId('DividendsCard')).not.toBeInTheDocument();
    expect(screen.getByTestId('PressureCard')).toBeInTheDocument();
  });

  it('shows dividends for an ETF', async () => {
    renderPage();
    await screen.findByRole('heading', { level: 1 });
    expect(screen.getByTestId('DividendsCard')).toBeInTheDocument();
  });
});
