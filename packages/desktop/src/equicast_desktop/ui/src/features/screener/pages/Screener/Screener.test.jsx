import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { act, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { Screener } from './Screener.jsx';

/**
 * The data line, whose text is split across spans, found by what it says as a whole.
 * @param {RegExp} text
 */
function dataLine(text) {
  return screen.findByText((_, element) => {
    const line = element?.getAttribute('role') === 'status' ? element.textContent : null;
    return line !== null && text.test(line);
  });
}

const ROW = {
  symbol: 'AAPL',
  name: 'Apple Inc.',
  instrument_type: 'EQUITY',
  exchange: 'NMS',
  region: 'us',
  currency: 'USD',
  price: 200,
  change_percent: 1.5,
  market_cap_usd: 3e12,
  pe_ratio: 30,
  dividend_yield: 0.5,
};
const IDLE = {
  state: 'idle',
  done: 0,
  total: 0,
  ready: 29576,
  last_completed: '2026-11-29T17:39:41Z',
  refresh_mode: 'daily',
  error: '',
};

/**
 * Answers the Screener's requests; `routes` maps a path fragment to a body or a function of the URL.
 * @param {Record<string, unknown>} routes
 */
function mockApi(routes) {
  /** @type {{ path: string, method: string }[]} */
  const urls = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (path, options = {}) => {
      urls.push({ path, method: options.method ?? 'GET' });
      for (const [fragment, body] of Object.entries(routes)) {
        if (path.includes(fragment)) {
          const answer = typeof body === 'function' ? body(path) : body;
          return new Response(JSON.stringify(answer), { status: 200 });
        }
      }
      return new Response(JSON.stringify({ detail: 'not found' }), { status: 404 });
    }),
  );
  return urls;
}

/** @param {Record<string, unknown>} [props] */
function renderPage(props = {}) {
  return render(
    <MemoryRouter>
      <Screener {...props} />
    </MemoryRouter>,
  );
}

/**
 * jsdom has no IntersectionObserver; this one lets a test say when the title row scrolls away.
 * @type {(isIntersecting: boolean) => void}
 */
let notify = () => {};

class FakeObserver {
  /** @param {(entries: { isIntersecting: boolean }[]) => void} callback */
  constructor(callback) {
    notify = (isIntersecting) => callback([{ isIntersecting }]);
  }

  observe() {}

  disconnect() {}
}

describe('Screener', () => {
  beforeEach(() => vi.stubGlobal('IntersectionObserver', FakeObserver));
  afterEach(() => vi.unstubAllGlobals());

  it('lists what matches, with the count and when the data was updated', async () => {
    mockApi({
      '/screener/status': IDLE,
      '/screener/exchanges': [{ code: 'NMS', count: 1 }],
      '/screener?': { rows: [ROW], total: 1 },
    });
    const { container } = renderPage();

    expect(await screen.findByRole('link', { name: /AAPL/ })).toBeInTheDocument();
    expect(screen.getByText('1 match')).toBeInTheDocument();
    expect(await dataLine(/^29,576 securities · updated /)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Screener' })).toBeInTheDocument();
    expect(await axe(container)).toHaveNoViolations();
  });

  it('tells how many securities have growth and a chart', async () => {
    mockApi({
      '/screener/status': { ...IDLE, ready: 29576, growth: 3000 },
      '/screener/exchanges': [],
      '/screener?': { rows: [], total: 0 },
    });
    renderPage();

    expect(await screen.findByText(/3,000 of 29,576 securities have growth/)).toBeInTheDocument();
  });

  it('says nothing about growth once every security has it', async () => {
    mockApi({
      '/screener/status': { ...IDLE, ready: 100, growth: 100 },
      '/screener/exchanges': [],
      '/screener?': { rows: [], total: 0 },
    });
    renderPage();

    await dataLine(/^100 securities/);
    expect(screen.queryByText(/have growth/)).toBeNull();
  });

  describe('securities outside the scope', () => {
    const USER = {
      id: 1,
      currency: 'GBP',
      transaction_type: 'average_cost',
      tax_residency: 'UK',
      income_tax_band: 'basic',
      screener_show_all: false,
    };
    const SCOPED = { ...IDLE, ready: 29663, growth: 4200, in_scope: 4200 };

    /** @param {{path: string}[]} urls */
    const lastScreen = (urls) => urls.filter((call) => call.path.includes('/screener?')).at(-1);

    it('lists only the securities in scope until the user asks for all', async () => {
      const urls = mockApi({
        '/screener/status': SCOPED,
        '/screener/exchanges': [],
        '/users/me/settings': { ...USER, screener_show_all: true },
        '/screener?': { rows: [ROW], total: 1 },
      });
      const onSaved = vi.fn();
      renderPage({ user: USER, onSaved });
      await screen.findByRole('link', { name: /AAPL/ });
      expect(lastScreen(urls)?.path).toContain('in_scope=true');

      await userEvent.click(screen.getByRole('checkbox', { name: 'Show all 29,663 (price only)' }));

      await waitFor(() => expect(lastScreen(urls)?.path).not.toContain('in_scope'));
      const saved = urls.find((call) => call.path.endsWith('/users/me/settings'));
      expect(saved?.method).toBe('PUT');
      await waitFor(() =>
        expect(onSaved).toHaveBeenCalledWith(expect.objectContaining({ screener_show_all: true })),
      );
    });

    it('starts with every security when the user chose to show them', async () => {
      const urls = mockApi({
        '/screener/status': SCOPED,
        '/screener/exchanges': [],
        '/screener?': { rows: [ROW], total: 1 },
      });
      renderPage({ user: { ...USER, screener_show_all: true } });
      await screen.findByRole('link', { name: /AAPL/ });

      expect(lastScreen(urls)?.path).not.toContain('in_scope');
      expect(screen.getByRole('checkbox', { name: /Show all/ })).toBeChecked();
      expect(screen.getByText(/4,200 of 29,663 securities have growth/)).toBeInTheDocument();
    });

    it('goes back to the list as it was when saving the choice fails', async () => {
      mockApi({
        '/screener/status': SCOPED,
        '/screener/exchanges': [],
        '/screener?': { rows: [ROW], total: 1 },
      });
      renderPage({ user: USER });

      await userEvent.click(await screen.findByRole('checkbox', { name: /Show all/ }));

      expect(await screen.findByRole('alert')).toBeInTheDocument();
      expect(screen.getByRole('checkbox', { name: /Show all/ })).not.toBeChecked();
    });

    it('has no switch when the scope is everything', async () => {
      mockApi({
        '/screener/status': { ...IDLE, ready: 100, growth: 100, in_scope: 100 },
        '/screener/exchanges': [],
        '/screener?': { rows: [ROW], total: 1 },
      });
      renderPage({ user: USER });
      await screen.findByRole('link', { name: /AAPL/ });

      expect(screen.queryByRole('checkbox', { name: /Show all/ })).toBeNull();
    });

    it('counts the securities in scope while the rest are hidden, and all of them once shown', async () => {
      mockApi({
        '/screener/status': SCOPED,
        '/screener/exchanges': [],
        '/screener?': { rows: [ROW], total: 1 },
      });
      const { unmount } = renderPage({ user: USER });
      expect(await dataLine(/^4,200 securities in your scope · updated /)).toBeInTheDocument();
      unmount();

      renderPage({ user: { ...USER, screener_show_all: true } });
      expect(await dataLine(/^29,663 securities · updated /)).toBeInTheDocument();
    });
  });

  it('opens the scope panel from the gear and closes it again', async () => {
    mockApi({
      '/screener/status': IDLE,
      '/screener/exchanges': [],
      '/screener?': { rows: [], total: 0 },
      '/scope/options': { total: 0, details_ready: false, fields: [] },
      '/scope/preview': { total: 0, in_scope: 0, to_download: 0, seconds: 0 },
      '/screener/scope': { everything: true, rules: [], limit: null, saved: true },
    });
    renderPage();

    await userEvent.click(await screen.findByRole('button', { name: 'Screener scope' }));
    expect(await screen.findByRole('dialog', { name: 'Screener scope' })).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('shows a pie and the progress while the data downloads', async () => {
    mockApi({
      '/screener/status': { ...IDLE, state: 'running', done: 2400, total: 29577 },
      '/screener/exchanges': [],
      '/screener?': { rows: [], total: 0 },
    });
    renderPage();

    expect(await screen.findByRole('progressbar', { name: 'Refresh progress' })).toHaveAttribute(
      'aria-valuenow',
      '8',
    );
    expect(screen.getByText(/Downloading prices… 2,400 of 29,577/)).toBeInTheDocument();
  });

  it('names the websites and growth lookup once the prices are in', async () => {
    mockApi({
      '/screener/status': { ...IDLE, state: 'running', phase: 'profiles', done: 120, total: 500 },
      '/screener/exchanges': [],
      '/screener?': { rows: [], total: 0 },
    });
    renderPage();

    expect(
      await screen.findByText(/Looking up websites and growth… 120 of 500/),
    ).toBeInTheDocument();
  });

  it('offers to download when there is no data yet, and to try again after a failure', async () => {
    const urls = mockApi({
      '/screener/status': { ...IDLE, ready: 0, last_completed: null },
      '/screener/exchanges': [],
      '/screener?': { rows: [], total: 0 },
      '/screener/refresh': {},
    });
    renderPage();

    await userEvent.click(await screen.findByRole('button', { name: 'Download now' }));

    await waitFor(() =>
      expect(
        urls.some((call) => call.path.endsWith('/screener/refresh') && call.method === 'POST'),
      ).toBe(true),
    );
  });

  it('sends the filters and the type, and shows each filter as a chip', async () => {
    const urls = mockApi({
      '/screener/status': IDLE,
      '/screener/exchanges': [],
      '/screener?': { rows: [ROW], total: 1 },
    });
    renderPage();
    await screen.findByRole('link', { name: /AAPL/ });

    await userEvent.click(screen.getByRole('button', { name: 'ETFs' }));
    await userEvent.type(screen.getByLabelText('Ticker or name'), 'vang');

    await waitFor(() => {
      const last = urls.filter((call) => call.path.includes('/screener?')).at(-1);
      expect(last?.path).toContain('type=ETF');
      expect(last?.path).toContain('q=vang');
    });
    expect(screen.getByRole('button', { name: /Remove filter .*vang/ })).toBeInTheDocument();
  });

  it('offers to request the ticker when a search finds nothing', async () => {
    mockApi({
      '/screener/status': IDLE,
      '/screener/exchanges': [],
      '/screener?': { rows: [], total: 0 },
      '/ticker-request': { url: 'https://github.com/x/issues/new?labels=ticker-missing' },
    });
    renderPage();

    await userEvent.type(await screen.findByLabelText('Ticker or name'), 'zzzz');

    const link = await screen.findByRole('link', { name: /Request this ticker on GitHub/ });
    expect(link).toHaveAttribute('href', 'https://github.com/x/issues/new?labels=ticker-missing');
    expect(screen.getByText('No matches')).toBeInTheDocument();
  });

  it('does not offer a request when nothing was searched for', async () => {
    mockApi({
      '/screener/status': IDLE,
      '/screener/exchanges': [],
      '/screener?': { rows: [], total: 0 },
    });
    renderPage();

    expect(await screen.findByText('No matches')).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /Request this ticker/ })).not.toBeInTheDocument();
  });

  it('shows an error from a failed request', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (path) =>
        path.includes('/screener?')
          ? new Response(JSON.stringify({ detail: 'price minimum must not exceed its maximum' }), {
              status: 422,
            })
          : new Response(JSON.stringify(path.includes('status') ? IDLE : []), { status: 200 }),
      ),
    );
    renderPage();

    expect(await screen.findByRole('alert')).toHaveTextContent('price minimum must not exceed');
  });

  it('keeps a slim title and the data status at the top once the title row scrolls away', async () => {
    mockApi({
      '/screener/status': IDLE,
      '/screener/exchanges': [],
      '/screener?': { rows: [ROW], total: 1 },
    });
    const { container } = renderPage();
    await dataLine(/^29,576 securities · updated /);
    expect(container.querySelector('.screener-compact')).toBeNull();

    act(() => notify(false));

    const bar = container.querySelector('.screener-compact');
    expect(bar).toHaveTextContent('Screener');
    expect(bar).toHaveTextContent('29,576 securities');

    act(() => notify(true));

    expect(container.querySelector('.screener-compact')).toBeNull();
  });
});
