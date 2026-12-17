import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { PieHeading } from './PieHeading.jsx';

vi.mock('../../../../icons/Icon.jsx', () => ({ Icon: () => null }));
vi.mock('../ChangeSkeleton/ChangeSkeleton.jsx', () => ({
  ChangeSkeleton: () => <div data-testid="skeleton" />,
}));
vi.mock('../../../../shared/components/GoalStrip/GoalStrip.jsx', () => ({
  GoalStrip: ({ pieId, hidden }) => <div data-testid="goals">{`${pieId} ${hidden}`}</div>,
}));

const pie = { id: 5, name: 'Tech', description: 'Big tech', icon: 'bs:BsCpu' };
const money = (/** @type {number} */ amount) => `£${amount}`;

/** @param {Record<string, any>} [props] */
const show = (props = {}) =>
  render(
    <PieHeading
      headingRef={() => {}}
      pie={pie}
      accountName="ISA"
      risk={<span>risk chip</span>}
      count={3}
      summary={null}
      hidden={false}
      money={money}
      actions={<button type="button">act</button>}
      {...props}
    />,
  );

/** @param {Record<string, any>} values */
const summary = (values) => ({ today_change: 0, today_pct: 0, updated: new Date(), ...values });

describe('PieHeading', () => {
  it('shows the pie, its holdings, account, risk and actions', () => {
    show();
    expect(screen.getByRole('heading', { name: 'Tech' })).toBeInTheDocument();
    expect(screen.getByText('3 holdings')).toBeInTheDocument();
    expect(screen.getByText('Big tech')).toHaveClass('account-description');
    expect(screen.getByText('ISA')).toBeInTheDocument();
    expect(screen.queryByText('GBP')).not.toBeInTheDocument();
    expect(screen.getByText('risk chip')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'act' })).toBeInTheDocument();
    expect(screen.getByTestId('goals')).toHaveTextContent('5 false');
  });

  it('uses the singular for one holding and leaves out a missing description', () => {
    show({ count: 1, pie: { ...pie, description: '' }, accountName: '' });
    expect(screen.getByText('1 holding')).toBeInTheDocument();
    expect(screen.queryByText('Big tech')).not.toBeInTheDocument();
    expect(screen.queryByText('ISA')).not.toBeInTheDocument();
  });

  it('shows a skeleton until the summary loads', () => {
    show();
    expect(screen.getByTestId('skeleton')).toBeInTheDocument();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });

  it('shows a gain with its percentage', () => {
    show({ summary: summary({ today_change: 12, today_pct: 1.234 }) });
    const status = screen.getByRole('status', { name: "Today's change" });
    expect(status).toHaveTextContent('+£12');
    expect(status).toHaveTextContent('▲ 1.23%');
    expect(screen.queryByTestId('skeleton')).not.toBeInTheDocument();
  });

  it('shows a loss', () => {
    show({ summary: summary({ today_change: -8, today_pct: -0.5 }) });
    const status = screen.getByRole('status');
    expect(status).toHaveTextContent('-£8');
    expect(status).toHaveTextContent('▼ 0.50%');
  });

  it('shows no change before the market has priced it', () => {
    show({ summary: summary({ today_change: null, today_pct: null }) });
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });

  it('masks the change when balances are hidden', () => {
    show({ hidden: true, summary: summary({ today_change: 12, today_pct: 1 }) });
    expect(screen.getByRole('status')).toHaveTextContent('••••••');
    expect(screen.getByTestId('goals')).toHaveTextContent('5 true');
  });
});
