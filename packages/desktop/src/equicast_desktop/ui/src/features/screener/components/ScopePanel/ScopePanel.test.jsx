import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ScopePanel } from './ScopePanel.jsx';

const SCOPE = {
  everything: false,
  rules: [{ field: 'region', values: ['us'] }],
  limit: 3000,
  growth_years: 1,
  saved: false,
};
const OPTIONS = {
  total: 29663,
  details_ready: true,
  fields: [
    {
      field: 'region',
      values: [
        { value: 'us', count: 8412 },
        { value: 'gb', count: 1950 },
      ],
    },
    { field: 'type', values: [{ value: 'ETF', count: 900 }] },
    { field: 'sector', values: [{ value: 'Energy', count: 300 }] },
    { field: 'exchange', values: [] },
    { field: 'industry', values: [] },
  ],
};
const IMPACT = { total: 29663, in_scope: 4200, to_download: 1150, seconds: 1200 };
const STATUS = {
  state: 'idle',
  done: 0,
  total: 0,
  ready: 100,
  last_completed: null,
  refresh_mode: 'daily',
  threads: 0,
  max_threads: 4,
  error: '',
};

/**
 * Answers the panel's requests; `routes` maps a path fragment to a body.
 * @param {Record<string, unknown>} [routes]
 */
function mockApi(routes = {}) {
  /** @type {{ path: string, method: string, body?: string }[]} */
  const calls = [];
  const answers = {
    '/scope/options': OPTIONS,
    '/scope/preview': IMPACT,
    '/screener/scope': SCOPE,
    '/screener/status': STATUS,
    ...routes,
  };
  vi.stubGlobal(
    'fetch',
    vi.fn(async (path, options = {}) => {
      calls.push({ path, method: options.method ?? 'GET', body: options.body });
      const found = Object.entries(answers).find(([fragment]) => path.includes(fragment));
      return found
        ? new Response(JSON.stringify(found[1]), { status: 200 })
        : new Response(JSON.stringify({ detail: 'not found' }), { status: 404 });
    }),
  );
  return calls;
}

function renderPanel() {
  const onClose = vi.fn();
  const onSaved = vi.fn();
  const view = render(<ScopePanel onClose={onClose} onSaved={onSaved} />);
  return { ...view, onClose, onSaved };
}

describe('ScopePanel', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shows the rules as chips with counts and a summary of what they cover', async () => {
    mockApi();
    const { container } = renderPanel();

    expect(await screen.findByRole('button', { name: 'Remove United States' })).toHaveTextContent(
      'United States · 8,412',
    );
    expect(await screen.findByText(/4,200 of 29,663 securities · about 20 min/)).toBeVisible();
    expect(screen.getByRole('radio', { name: 'Selected' })).toBeChecked();
    // The shared Drawer puts role=dialog on an aside, which axe flags in every screen using it.
    expect(
      await axe(container, { rules: { 'aria-allowed-role': { enabled: false } } }),
    ).toHaveNoViolations();
  });

  it('says what saving does and saves the rules', async () => {
    const calls = mockApi();
    const { onClose, onSaved } = renderPanel();

    await userEvent.click(
      await screen.findByRole('button', { name: 'Save and download 1,150 new securities' }),
    );

    await waitFor(() => expect(onSaved).toHaveBeenCalled());
    expect(onClose).toHaveBeenCalled();
    const put = calls.find((call) => call.method === 'PUT');
    expect(JSON.parse(put?.body ?? '{}')).toEqual({
      everything: false,
      rules: [{ field: 'region', values: ['us'] }],
      limit: 3000,
      growth_years: 1,
    });
  });

  it('saves the chosen growth years and words the copy to match', async () => {
    const calls = mockApi();
    renderPanel();

    await userEvent.selectOptions(await screen.findByLabelText('Growth (years)'), '5');
    expect(screen.getAllByText(/5-year growth and chart/).length).toBeGreaterThan(0);
    await userEvent.click(await screen.findByRole('button', { name: /^Save/ }));

    await waitFor(() => expect(calls.some((call) => call.method === 'PUT')).toBe(true));
    const put = calls.find((call) => call.method === 'PUT');
    expect(JSON.parse(put?.body ?? '{}').growth_years).toBe(5);
  });

  it('adds a value to a rule and removes it again', async () => {
    mockApi();
    renderPanel();

    await userEvent.selectOptions(await screen.findByLabelText('Add to rule 1'), 'gb');
    expect(screen.getByRole('button', { name: 'Remove United Kingdom' })).toHaveTextContent(
      'United Kingdom · 1,950',
    );

    await userEvent.click(screen.getByRole('button', { name: 'Remove United Kingdom' }));
    expect(screen.queryByRole('button', { name: 'Remove United Kingdom' })).toBeNull();
  });

  it('adds a rule, changes its field and removes it', async () => {
    mockApi();
    renderPanel();

    await userEvent.click(await screen.findByRole('button', { name: 'Add a rule' }));
    await userEvent.selectOptions(screen.getByLabelText('Field of rule 2'), 'tickers');
    await userEvent.type(screen.getByLabelText('Tickers to add to rule 2'), 'aapl, msft{Enter}');

    expect(screen.getByRole('button', { name: 'Remove AAPL' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Remove MSFT' })).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Remove rule 2' }));
    expect(screen.queryByLabelText('Field of rule 2')).toBeNull();
  });

  it('greys out the rules when everything is chosen', async () => {
    mockApi();
    renderPanel();

    await userEvent.click(await screen.findByRole('radio', { name: 'Everything' }));

    expect(screen.getByRole('group', { name: 'Rules' })).toBeDisabled();
  });

  it('turns the limit on and off', async () => {
    mockApi();
    renderPanel();

    const toggle = await screen.findByRole('checkbox', { name: 'Only the largest by market cap' });
    expect(screen.getByRole('spinbutton', { name: 'How many to keep' })).toHaveValue(3000);
    await userEvent.click(toggle);

    expect(screen.queryByRole('spinbutton', { name: 'How many to keep' })).toBeNull();
  });

  it('says sector and industry are available after the first download', async () => {
    mockApi({ '/scope/options': { ...OPTIONS, details_ready: false } });
    renderPanel();

    await userEvent.click(await screen.findByRole('button', { name: 'Add a rule' }));
    await userEvent.selectOptions(screen.getByLabelText('Field of rule 2'), 'sector');

    expect(screen.getByText('Available after the first download.')).toBeInTheDocument();
    expect(screen.getByLabelText('Add to rule 2')).toBeDisabled();
  });

  it('shows why the scope could not be loaded', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(JSON.stringify({ detail: 'offline' }), { status: 500 })),
    );
    renderPanel();

    const alerts = await screen.findAllByRole('alert');
    expect(alerts[0]).toHaveTextContent('offline');
  });

  it('keeps the panel open and shows the error when saving fails', async () => {
    mockApi();
    const { onClose } = renderPanel();
    await screen.findByRole('button', { name: 'Remove United States' });
    vi.stubGlobal(
      'fetch',
      vi.fn(
        async () =>
          new Response(JSON.stringify({ detail: 'a rule needs a value' }), { status: 422 }),
      ),
    );

    await userEvent.click(screen.getByRole('button', { name: /^Save/ }));

    expect(await screen.findByRole('alert')).toHaveTextContent('a rule needs a value');
    expect(onClose).not.toHaveBeenCalled();
  });

  it('closes without saving on Cancel', async () => {
    const calls = mockApi();
    const { onClose } = renderPanel();

    await userEvent.click(await screen.findByRole('button', { name: 'Cancel' }));

    expect(onClose).toHaveBeenCalled();
    expect(calls.some((call) => call.method === 'PUT')).toBe(false);
  });
});
