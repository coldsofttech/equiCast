import { describe, expect, it, vi } from 'vitest';
import { pieStats, pieSummaryItems } from './pieSummary.js';

vi.mock('../../../utils/format.js', async (importOriginal) => ({
  ...(await importOriginal()),
  formatMoneyCompact: (/** @type {number} */ amount) => `c${amount}`,
}));

const holdings = [
  { symbol: 'AAA', quantity: 1, average_price: 100, value: 150, actual_pct: 75 },
  { symbol: 'BBB', quantity: 1, average_price: 100, value: 50, actual_pct: 25 },
  { symbol: 'CCC', quantity: 0, average_price: 0, value: 0, actual_pct: null },
  { symbol: 'DDD', quantity: 1, average_price: 10, value: null, actual_pct: null },
];

describe('pieStats', () => {
  it('totals the pie and finds its standout holdings', () => {
    const stats = pieStats(holdings);
    expect(stats).toMatchObject({
      value: 200,
      invested: 210,
      count: 3,
      best: { symbol: 'AAA', pct: 50 },
      worst: { symbol: 'BBB', pct: -50 },
      top: { symbol: 'AAA', pct: 75 },
    });
    expect(stats.profit).toBe(-10);
    expect(stats.profitPct).toBeCloseTo(-4.76, 2);
  });

  it('has no worst when only one holding has a return', () => {
    const stats = pieStats([holdings[0]]);
    expect(stats.best?.symbol).toBe('AAA');
    expect(stats.worst).toBeUndefined();
  });

  it('has a profit of zero percent without anything invested', () => {
    expect(pieStats([])).toMatchObject({ value: 0, invested: 0, profitPct: 0, top: undefined });
  });
});

describe('pieSummaryItems', () => {
  const stats = /** @type {ReturnType<typeof pieStats>} */ ({
    value: 1000,
    invested: 800,
    profit: 200,
    profitPct: 25,
    count: 3,
  });
  const summary = { realised: 0, today_change: 5, today_pct: 0.5, updated: new Date() };
  const byLabel = (/** @type {any[]} */ items, /** @type {string} */ label) =>
    items.find((item) => item.label === label);

  it('shows the figures of the pie', () => {
    const items = pieSummaryItems(stats, summary, 'USD', false);
    expect(items.map((item) => item.label)).toEqual([
      'Total value',
      'Invested',
      'Holdings',
      'Today',
      'Profit / loss',
      'Income / dividends',
    ]);
    expect(byLabel(items, 'Total value').short).toBe('c1000');
    expect(byLabel(items, 'Holdings').value).toBe('3');
    expect(byLabel(items, 'Today')).toMatchObject({ pct: '+0.50%', profit: 5 });
    expect(byLabel(items, 'Profit / loss')).toMatchObject({ pct: '+25.0%', profit: 200 });
  });

  it('signs a loss', () => {
    const items = pieSummaryItems({ ...stats, profit: -50, profitPct: -6.25 }, null, 'USD', false);
    expect(byLabel(items, 'Profit / loss').pct).toBe('-6.3%');
    expect(byLabel(items, 'Profit / loss').value).toMatch(/^-/);
  });

  it('shows a dash for today until there is a summary', () => {
    expect(byLabel(pieSummaryItems(stats, null, 'USD', false), 'Today')).toEqual({
      label: 'Today',
      value: '—',
    });
  });

  it('masks amounts and percentages when balances are hidden', () => {
    const items = pieSummaryItems(stats, summary, 'USD', true);
    expect(byLabel(items, 'Total value')).toMatchObject({ value: '••••••', short: '••••••' });
    expect(byLabel(items, 'Today').pct).toBe('••••');
    expect(byLabel(items, 'Profit / loss').pct).toBe('••••');
  });
});
