import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AccountHighlights } from './AccountHighlights.jsx';

const money = (/** @type {number} */ amount) => `£${amount}`;
const stats = {
  pies: 2,
  direct: 1,
  best: { name: 'AAPL', pct: 12.34 },
  worst: { name: 'TSLA', pct: -5 },
  bestPie: { name: 'Tech', pct: 8 },
  worstPie: { name: 'Bonds', pct: -1 },
  top: { name: 'AAPL', pct: 40.04 },
};

/** @param {Record<string, any>} [props] */
const show = (props = {}) =>
  render(
    <AccountHighlights
      stats={/** @type {any} */ (stats)}
      profit={30}
      realised={10}
      hidden={false}
      money={money}
      {...props}
    />,
  );

describe('AccountHighlights', () => {
  it('lists the counts, best and worst, top weight and realised profit', () => {
    show();
    const list = screen.getByRole('list', { name: 'Account highlights' });
    expect(list).toHaveTextContent('2 pies · 1 direct holding');
    expect(list).toHaveTextContent('Best AAPL +12.3%');
    expect(list).toHaveTextContent('Worst TSLA -5.0%');
    expect(list).toHaveTextContent('Best pie Tech +8.0%');
    expect(list).toHaveTextContent('Worst pie Bonds -1.0%');
    expect(list).toHaveTextContent('Top weight AAPL 40.0%');
    expect(list).toHaveTextContent('Realised £10 · Unrealised £30');
  });

  it('uses singular and plural nouns', () => {
    show({ stats: { pies: 1, direct: 3 } });
    expect(screen.getByRole('list')).toHaveTextContent('1 pie · 3 direct holdings');
  });

  it('leaves out marks that do not exist', () => {
    show({ stats: { pies: 0, direct: 0 } });
    expect(screen.queryByText(/Best/)).not.toBeInTheDocument();
    expect(screen.queryByText(/Top weight/)).not.toBeInTheDocument();
  });

  it('waits for the summary before showing realised profit', () => {
    show({ realised: null });
    expect(screen.queryByText(/Realised/)).not.toBeInTheDocument();
  });

  it('masks the amounts when balances are hidden', () => {
    show({ hidden: true });
    expect(screen.getByRole('list')).toHaveTextContent('Realised •••• · Unrealised ••••');
  });
});
