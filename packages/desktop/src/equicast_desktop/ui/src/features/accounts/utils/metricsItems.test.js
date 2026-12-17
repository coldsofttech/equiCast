import { describe, expect, it } from 'vitest';
import { metricsItems } from './metricsItems.js';

const metrics = {
  value: 240,
  invested: 200,
  profit: 40,
  profit_pct: 20,
  holdings_count: 3,
  income: 0,
};

describe('metricsItems', () => {
  it('lists value, invested, holdings, profit or loss and income', () => {
    const items = metricsItems(metrics, false, 'GBP', false);
    expect(items.map((item) => item.label)).toEqual([
      'Value',
      'Invested',
      'Holdings',
      'Today',
      'Profit / loss',
      'Income / dividends',
    ]);
    expect(items[4]).toMatchObject({ value: '+£40.00', pct: '+20.0%', profit: 40 });
  });

  it('says Loading… for profit or loss while a price is on its way', () => {
    const item = metricsItems(metrics, true, 'GBP', false)[4];
    expect(item).toMatchObject({ value: 'Loading…', pct: '', profit: 0 });
  });

  it('hides the amounts when balances are hidden', () => {
    const items = metricsItems(metrics, false, 'GBP', true);
    expect(items[0].value).toBe('••••••');
    expect(items[4].value).toBe('••••••');
  });
});
