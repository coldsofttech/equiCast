import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axe } from 'vitest-axe';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { PieActivity } from './PieActivity.jsx';

// The allocation charts have their own tests and responses.
vi.mock('../PieAllocations/PieAllocations.jsx', () => ({ PieAllocations: () => null }));

const renderActivity = () =>
  render(
    <PieActivity
      accountId={1}
      pieId={2}
      holdings={[{ symbol: 'AAPL', base_currency: 'USD' }]}
      instruments={{}}
      money={(amount) => String(amount)}
      currency="GBP"
      balancesHidden={false}
      onChanged={() => {}}
    />,
  );

describe('PieActivity', () => {
  beforeEach(() => {
    // The lazy sections open as soon as they are observed.
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        constructor(callback) {
          this.callback = callback;
        }
        observe() {
          this.callback([{ isIntersecting: true }]);
        }
        disconnect() {}
      },
    );
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('[]', { headers: { 'Content-Type': 'application/json' } })),
    );
  });

  afterEach(() => vi.unstubAllGlobals());

  it('asks for the exchange rate of a holding in another currency', async () => {
    renderActivity();

    await userEvent.click(await screen.findByRole('button', { name: 'Add transaction' }));
    const dialog = within(screen.getByRole('dialog'));
    await userEvent.type(dialog.getByLabelText(/Holding/), 'AAPL');

    expect(dialog.getByLabelText(/FX rate|Exchange rate/i)).toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = renderActivity();
    await screen.findByRole('button', { name: 'Add transaction' });

    expect(await axe(container)).toHaveNoViolations();
  });
});
