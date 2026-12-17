import { describe, expect, it, vi } from 'vitest';
import { accountStats, accountSummaryItems, combineHoldings } from './accountSummary.js';

vi.mock('../../../utils/format.js', async (importOriginal) => ({
  ...(await importOriginal()),
  formatMoneyCompact: (/** @type {number} */ amount) => `c${amount}`,
}));

describe('combineHoldings', () => {
  it('counts a symbol held directly and in pies once, adding it up', () => {
    const combined = combineHoldings(
      [{ ticker: 'aapl', quantity: 2, value: 200, profit: 20, price: 100 }],
      [
        { holdings: [{ symbol: 'AAPL', quantity: 3, value: 330, profit: 30 }] },
        { holdings: [{ symbol: 'MSFT', quantity: 1, value: 50, profit: -10 }] },
      ],
    );
    expect(combined).toEqual([
      { symbol: 'AAPL', quantity: 5, value: 530, average_price: 96 },
      { symbol: 'MSFT', quantity: 1, value: 50, average_price: 60 },
    ]);
  });

  it('keeps the value unknown for a direct holding that has no price yet', () => {
    const [only] = combineHoldings(
      [{ ticker: 'NEW', quantity: 2, value: 0, profit: 0, price: null }],
      [],
    );
    expect(only.value).toBeNull();
  });

  it('has an average price of zero without shares', () => {
    const [only] = combineHoldings(
      [{ ticker: 'X', quantity: 0, value: 0, profit: 0, price: 1 }],
      [],
    );
    expect(only.average_price).toBe(0);
  });
});

describe('accountStats', () => {
  const holdings = [
    { symbol: 'AAA', quantity: 1, average_price: 100, value: 150 },
    { symbol: 'BBB', quantity: 1, average_price: 100, value: 50 },
    { symbol: 'CCC', quantity: 0, average_price: 0, value: 0 },
    { symbol: 'DDD', quantity: 1, average_price: 10, value: null },
  ];
  const pies = [
    { name: 'Up', value: 120, profit: 20 },
    { name: 'Down', value: 80, profit: -20 },
  ];

  it('finds the best and worst holding and pie and the top weight', () => {
    const stats = accountStats(holdings, pies, 2);
    expect(stats).toMatchObject({
      count: 3,
      pies: 2,
      direct: 2,
      best: { name: 'AAA', pct: 50 },
      worst: { name: 'BBB', pct: -50 },
      bestPie: { name: 'Up', pct: 20 },
      worstPie: { name: 'Down', pct: -20 },
    });
    expect(stats.top).toEqual({ name: 'AAA', pct: 75 });
  });

  it('has no worst when there is only one to compare', () => {
    const stats = accountStats([holdings[0]], [pies[0]], 1);
    expect(stats.best?.name).toBe('AAA');
    expect(stats.worst).toBeUndefined();
    expect(stats.worstPie).toBeUndefined();
  });

  it('has nothing standing out without holdings', () => {
    const stats = accountStats([], [], 0);
    expect(stats).toMatchObject({ count: 0, best: undefined, top: undefined });
  });
});

describe('accountSummaryItems', () => {
  const account = { value: 1000, cost: 800, profit: 200, profit_pct: 25, unpriced_count: 0 };
  const stats = /** @type {any} */ ({ count: 4 });
  const summary = { realised: 0, today_change: -12.5, today_pct: -1.25, updated: new Date() };
  const byLabel = (/** @type {any[]} */ items, /** @type {string} */ label) =>
    items.find((item) => item.label === label);

  it('shows the value, invested, holdings, today and profit', () => {
    const items = accountSummaryItems(account, stats, summary, 'USD', false);
    expect(items.map((item) => item.label)).toEqual([
      'Value',
      'Invested',
      'Holdings',
      'Today',
      'Profit / loss',
      'Income / dividends',
    ]);
    expect(byLabel(items, 'Value').value).toContain('1,000');
    expect(byLabel(items, 'Value').short).toBe('c1000');
    expect(byLabel(items, 'Holdings').value).toBe('4');
    expect(byLabel(items, 'Today')).toMatchObject({ pct: '-1.25%', profit: -12.5 });
    expect(byLabel(items, 'Today').value).toMatch(/^-.*12\.50$/);
    expect(byLabel(items, 'Profit / loss')).toMatchObject({ pct: '+25.0%', profit: 200 });
  });

  it('shows a dash for today until there is a summary', () => {
    const items = accountSummaryItems(account, stats, null, 'USD', false);
    expect(byLabel(items, 'Today')).toEqual({ label: 'Today', value: '—' });
  });

  it('says it is loading while holdings are unpriced', () => {
    const items = accountSummaryItems({ ...account, unpriced_count: 1 }, stats, null, 'USD', false);
    expect(byLabel(items, 'Profit / loss')).toMatchObject({
      value: 'Loading…',
      short: 'Loading…',
      pct: '',
      profit: 0,
    });
  });

  it('masks every amount when balances are hidden', () => {
    const items = accountSummaryItems(account, stats, summary, 'USD', true);
    expect(byLabel(items, 'Value')).toMatchObject({ value: '••••••', short: '••••••' });
    expect(byLabel(items, 'Today').pct).toBe('••••');
    expect(byLabel(items, 'Profit / loss')).toMatchObject({ value: '••••••', pct: '••••' });
    expect(byLabel(items, 'Holdings').value).toBe('4');
  });
});
