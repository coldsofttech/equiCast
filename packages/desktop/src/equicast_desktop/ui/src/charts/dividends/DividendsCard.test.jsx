import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { getDividends } from '../../api/instruments/index.js';
import { DividendsCard } from './DividendsCard.jsx';

vi.mock('../../api/instruments/index.js', () => ({ getDividends: vi.fn() }));
vi.mock('../../shared/components/Drawer/Drawer.jsx', () => ({
  Drawer: (
    /** @type {{ open: boolean, title: string, children: import('react').ReactNode }} */ {
      open,
      title,
      children,
    },
  ) =>
    open ? (
      <div role="dialog" aria-label={title}>
        {children}
      </div>
    ) : null,
}));

const year = new Date().getFullYear();
/**
 * @param {string} date
 * @param {number} [amount]
 */
const payment = (date, amount = 0.1) => ({ date, amount, currency: 'GBP' });
/** @param {string} iso */
const longDate = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });

// Four payments across two calendar years, oldest first as the API returns them.
const payments = [
  payment(`${year - 2}-03-01`),
  payment(`${year - 2}-09-01`),
  payment(`${year - 1}-03-01`),
  payment(`${year - 1}-09-01`),
];

describe('DividendsCard', () => {
  afterEach(() => vi.resetAllMocks());

  it('shows the newest payments as tiles, three at a time', async () => {
    vi.mocked(getDividends).mockResolvedValue({ payments });
    render(<DividendsCard symbol="AAA" currency="GBP" />);
    expect(await screen.findByRole('heading', { name: 'Dividends' })).toBeInTheDocument();
    expect(screen.getAllByText('Ex-dividend date')).toHaveLength(3);
    expect(screen.getByText(longDate(`${year - 1}-09-01`))).toBeInTheDocument();
    expect(screen.queryByText(longDate(`${year - 2}-03-01`))).not.toBeInTheDocument();
    expect(getDividends).toHaveBeenCalledWith('AAA', 'GBP');
  });

  it('shows the amount in the user currency and what it was originally', async () => {
    vi.mocked(getDividends).mockResolvedValue({
      payments: [{ date: `${year - 1}-03-01`, amount: 0.1, currency: 'USD', converted: 0.08 }],
    });
    render(<DividendsCard symbol="AAA" currency="GBP" />);
    expect(await screen.findByText('£0.08')).toBeInTheDocument();
    expect(screen.getByText(/\(\$0\.10\)/)).toBeInTheDocument();
  });

  it('is left out for an instrument that paid nothing', async () => {
    vi.mocked(getDividends).mockResolvedValue({ payments: [] });
    const { container } = render(<DividendsCard symbol="AAA" />);
    await vi.waitFor(() => expect(getDividends).toHaveBeenCalled());
    expect(container).toBeEmptyDOMElement();
  });

  it('shows a failed call', async () => {
    vi.mocked(getDividends).mockRejectedValue(new Error('Boom'));
    render(<DividendsCard symbol="AAA" />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Boom');
  });

  it('offers See all only when there are more payments than tiles', async () => {
    vi.mocked(getDividends).mockResolvedValue({ payments: payments.slice(0, 3) });
    render(<DividendsCard symbol="AAA" />);
    await screen.findByRole('heading', { name: 'Dividends' });
    expect(screen.queryByRole('button', { name: /See all/ })).not.toBeInTheDocument();
  });

  describe('the full record', () => {
    async function openAll() {
      vi.mocked(getDividends).mockResolvedValue({ payments });
      const view = render(<DividendsCard symbol="AAA" />);
      await userEvent.click(await screen.findByRole('button', { name: 'See all (4)' }));
      return { ...view, dialog: screen.getByRole('dialog', { name: 'Dividends' }) };
    }

    it('summarises the payments and lists each in a table', async () => {
      const { dialog } = await openAll();
      expect(within(dialog).getByText(/4 payments · £0\.40 in total/)).toBeInTheDocument();
      // A header row and a row per payment.
      expect(within(dialog).getAllByRole('row')).toHaveLength(5);
    });

    it('sorts the table', async () => {
      const { dialog } = await openAll();
      await userEvent.click(within(dialog).getByRole('button', { name: 'Oldest first' }));
      const [, first] = within(dialog).getAllByRole('row');
      expect(first).toHaveTextContent(longDate(`${year - 2}-03-01`));
      await userEvent.click(within(dialog).getByRole('button', { name: 'Newest first' }));
      const [, newest] = within(dialog).getAllByRole('row');
      expect(newest).toHaveTextContent(longDate(`${year - 1}-09-01`));
    });

    it('narrows to one year and back', async () => {
      const { dialog } = await openAll();
      await userEvent.click(within(dialog).getByRole('button', { name: String(year - 2) }));
      expect(within(dialog).getByText(/2 payments · £0\.20 in total/)).toBeInTheDocument();
      await userEvent.click(within(dialog).getByRole('button', { name: 'All' }));
      expect(within(dialog).getByText(/4 payments/)).toBeInTheDocument();
    });

    it('switches the chart between each payment and each year', async () => {
      const { dialog } = await openAll();
      expect(
        within(dialog).getByRole('img', { name: /Dividends per payment/ }),
      ).toBeInTheDocument();
      await userEvent.click(within(dialog).getByRole('button', { name: 'Per year' }));
      expect(within(dialog).getByRole('img', { name: /Dividends per year/ })).toBeInTheDocument();
      expect(
        within(dialog).getByText(String(year - 1), { selector: 'strong' }),
      ).toBeInTheDocument();
    });
  });

  it('has no accessibility violations', async () => {
    vi.mocked(getDividends).mockResolvedValue({ payments });
    const { container } = render(<DividendsCard symbol="AAA" />);
    await screen.findByRole('heading', { name: 'Dividends' });
    await userEvent.click(screen.getByRole('button', { name: 'See all (4)' }));
    expect(await axe(container)).toHaveNoViolations();
    expect(await axe(screen.getByRole('dialog'))).toHaveNoViolations();
  });
});
