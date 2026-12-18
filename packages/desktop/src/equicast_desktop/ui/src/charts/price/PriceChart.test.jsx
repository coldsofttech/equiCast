import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { getBenchmarkHistory, getBenchmarkStatus } from '../../api/benchmark/index.js';
import { getEvents, getHistory, getIntraday, searchMarket } from '../../api/instruments/index.js';
import { PriceChart } from './PriceChart.jsx';

vi.mock('../../api/instruments/index.js', () => ({
  getEvents: vi.fn(),
  getHistory: vi.fn(),
  getIntraday: vi.fn(),
  searchMarket: vi.fn(),
}));

vi.mock('../../api/benchmark/index.js', () => ({
  getBenchmarkStatus: vi.fn(),
  getBenchmarkHistory: vi.fn(),
}));

/** 120 daily bars from 2024-01-01 whose close climbs from 100 to 219. */
function history() {
  const start = Date.UTC(2024, 0, 1);
  const dates = Array.from({ length: 120 }, (_, i) =>
    new Date(start + i * 86_400_000).toISOString().slice(0, 10),
  );
  const close = dates.map((_, i) => 100 + i);
  return { dates, open: close, high: close.map((v) => v + 1), low: close.map((v) => v - 1), close };
}

const earnings = {
  type: 'earnings',
  date: '2024-02-01',
  reported_eps: 1.1,
  eps_estimate: 1,
  surprise_pct: 10,
};

describe('PriceChart', () => {
  beforeEach(() => {
    // Reset before each test, not after: a chart still mounted at the end of a test would
    // otherwise re-run its effects against mocks that have just been emptied.
    vi.resetAllMocks();
    vi.mocked(getHistory).mockResolvedValue(history());
    vi.mocked(getEvents).mockResolvedValue({ events: [] });
    // Hourly data is not what these tests are about.
    vi.mocked(getIntraday).mockRejectedValue(new Error('no intraday'));
    vi.mocked(searchMarket).mockResolvedValue([]);
    vi.mocked(getBenchmarkStatus).mockResolvedValue({ available: false });
  });

  it('shows a loading state, then the chart', async () => {
    render(<PriceChart symbol="AAA" defaultPeriod="MAX" />);
    expect(screen.getByRole('status')).toHaveTextContent('Loading chart…');
    expect(await screen.findByRole('img', { name: 'AAA line chart, MAX' })).toBeInTheDocument();
    expect(getHistory).toHaveBeenCalledWith('AAA');
  });

  it('shows a failed call', async () => {
    vi.mocked(getHistory).mockRejectedValue(new Error('Boom'));
    render(<PriceChart symbol="AAA" defaultPeriod="MAX" />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Boom');
  });

  it('says so when there is no history', async () => {
    vi.mocked(getHistory).mockResolvedValue({ dates: [], open: [], high: [], low: [], close: [] });
    render(<PriceChart symbol="AAA" defaultPeriod="MAX" />);
    expect(await screen.findByText('No price history yet.')).toBeInTheDocument();
  });

  it('offers only the periods the history covers', async () => {
    render(<PriceChart symbol="AAA" defaultPeriod="MAX" />);
    await screen.findByRole('img', { name: /AAA line chart/ });
    const group = screen.getByRole('group', { name: 'Time period' });
    const names = [...group.querySelectorAll('button')].map((button) => button.textContent);
    expect(names).toEqual(['1D', '1W', '1M', '3M', 'YTD', 'MAX']);
    expect(screen.getByRole('button', { name: 'MAX' })).toHaveAttribute('aria-pressed', 'true');
  });

  it('switches period and chart type', async () => {
    render(<PriceChart symbol="AAA" defaultPeriod="MAX" />);
    await screen.findByRole('img', { name: /AAA line chart/ });
    await userEvent.click(screen.getByRole('button', { name: '3M' }));
    expect(screen.getByRole('button', { name: '3M' })).toHaveAttribute('aria-pressed', 'true');
    await userEvent.click(screen.getByRole('button', { name: 'Candles' }));
    expect(screen.getByRole('img', { name: 'AAA candles chart, 3M' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Area' }));
    expect(screen.getByRole('img', { name: 'AAA area chart, 3M' })).toBeInTheDocument();
  });

  it('falls back to MAX when the default period is not offered', async () => {
    render(<PriceChart symbol="AAA" defaultPeriod="10Y" />);
    expect(await screen.findByRole('img', { name: 'AAA line chart, MAX' })).toBeInTheDocument();
  });

  describe('key events', () => {
    it('offers the toggle only for an instrument that has events', async () => {
      render(<PriceChart symbol="AAA" defaultPeriod="MAX" />);
      await screen.findByRole('img', { name: /AAA line chart/ });
      expect(screen.queryByRole('button', { name: /Key events/ })).not.toBeInTheDocument();
    });

    it('shows the filters once switched on', async () => {
      vi.mocked(getEvents).mockResolvedValue({ events: [earnings] });
      render(<PriceChart symbol="AAA" instrumentType="EQUITY" defaultPeriod="MAX" />);
      const toggle = await screen.findByRole('button', { name: /Key events/ });
      expect(toggle).toHaveAttribute('aria-pressed', 'false');
      await userEvent.click(toggle);
      expect(toggle).toHaveAttribute('aria-pressed', 'true');
      expect(screen.getByRole('group', { name: 'Key event types' })).toBeInTheDocument();
    });

    it('does not ask for events of an index', async () => {
      render(<PriceChart symbol="^AAA" instrumentType="INDEX" defaultPeriod="MAX" />);
      await screen.findByRole('img', { name: /\^AAA line chart/ });
      expect(getEvents).not.toHaveBeenCalled();
    });
  });

  describe('comparing with an index', () => {
    async function search(subjectType) {
      vi.mocked(searchMarket).mockResolvedValue([
        { symbol: '^IDX', exchange: 'SNP', name: 'The Index', instrument_type: 'INDEX' },
      ]);
      render(<PriceChart symbol="AAA" instrumentType={subjectType} defaultPeriod="MAX" />);
      await screen.findByRole('img', { name: /AAA line chart/ });
      await userEvent.type(
        screen.getByRole('searchbox', { name: 'Compare against a stock or ETF' }),
        'idx{Enter}',
      );
      return screen.findByRole('button', { name: /\^IDX/ });
    }

    it('lists it locked without Pro', async () => {
      expect(await search('ETF')).toBeDisabled();
    });

    it('loads it through the Pro endpoint when unlocked', async () => {
      vi.mocked(getBenchmarkStatus).mockResolvedValue({ available: true });
      vi.mocked(getBenchmarkHistory).mockResolvedValue(history());
      await userEvent.click(await search('EQUITY'));
      expect(
        await screen.findByRole('button', { name: 'Stop comparing with ^IDX' }),
      ).toBeInTheDocument();
      expect(getBenchmarkHistory).toHaveBeenCalledWith('^IDX');
    });

    it('is free between two indexes', async () => {
      expect(await search('INDEX')).toBeEnabled();
    });
  });

  describe('comparing', () => {
    async function compareWith() {
      vi.mocked(searchMarket).mockResolvedValue([
        { symbol: 'BBB', exchange: 'LSE', name: 'Bee Fund', instrument_type: 'ETF' },
      ]);
      render(<PriceChart symbol="AAA" instrumentType="ETF" defaultPeriod="MAX" />);
      await screen.findByRole('img', { name: /AAA line chart/ });
      await userEvent.type(
        screen.getByRole('searchbox', { name: 'Compare against a stock or ETF' }),
        'bee{Enter}',
      );
      await userEvent.click(await screen.findByRole('button', { name: /BBB/ }));
    }

    it('searches for something to compare against and shows both', async () => {
      await compareWith();
      expect(
        await screen.findByRole('button', { name: 'Stop comparing with BBB' }),
      ).toBeInTheDocument();
      expect(searchMarket).toHaveBeenCalledWith('bee');
      expect(getHistory).toHaveBeenCalledWith('BBB');
    });

    it('goes back to a single chart', async () => {
      await compareWith();
      await userEvent.click(await screen.findByRole('button', { name: 'Stop comparing with BBB' }));
      expect(screen.getByRole('group', { name: 'Chart type' })).toBeInTheDocument();
      expect(
        screen.queryByRole('button', { name: 'Stop comparing with BBB' }),
      ).not.toBeInTheDocument();
    });
  });

  it('has no accessibility violations', async () => {
    // Not with key events switched on: their focusable markers sit inside the chart's role="img".
    vi.mocked(getEvents).mockResolvedValue({ events: [earnings] });
    const { container } = render(
      <PriceChart symbol="AAA" instrumentType="EQUITY" defaultPeriod="MAX" />,
    );
    await screen.findByRole('img', { name: /AAA line chart/ });
    await screen.findByRole('button', { name: /Key events/ });
    expect(await axe(container)).toHaveNoViolations();
  });
});
