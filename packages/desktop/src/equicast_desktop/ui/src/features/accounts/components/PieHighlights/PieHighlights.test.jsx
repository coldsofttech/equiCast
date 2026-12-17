import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { PieHighlights } from './PieHighlights.jsx';

const money = (/** @type {number} */ amount) => `£${amount}`;
const stats = {
  best: { symbol: 'AAPL', pct: 12.34 },
  worst: { symbol: 'TSLA', pct: -5 },
  top: { symbol: 'AAPL', pct: 40.04 },
  profit: 30,
};

/** @param {Record<string, any>} [props] */
const show = (props = {}) =>
  render(
    <PieHighlights
      stats={/** @type {any} */ (stats)}
      realised={10}
      hidden={false}
      money={money}
      {...props}
    />,
  );

describe('PieHighlights', () => {
  it('lists the best and worst holding, top weight and realised profit', () => {
    show();
    const list = screen.getByRole('list', { name: 'Pie highlights' });
    expect(list).toHaveTextContent('Best AAPL +12.3%');
    expect(list).toHaveTextContent('Worst TSLA -5.0%');
    expect(list).toHaveTextContent('Top weight AAPL 40.0%');
    expect(list).toHaveTextContent('Realised £10 · Unrealised £30');
  });

  it('masks the amounts when balances are hidden', () => {
    show({ hidden: true });
    expect(screen.getByRole('list')).toHaveTextContent('Realised •••• · Unrealised ••••');
  });

  it('waits for the summary before showing realised profit', () => {
    show({ realised: null });
    expect(screen.queryByText(/Realised/)).not.toBeInTheDocument();
  });

  it('shows nothing when there is nothing to say', () => {
    show({ stats: { profit: 0 }, realised: null });
    expect(screen.queryByRole('list')).not.toBeInTheDocument();
  });
});
