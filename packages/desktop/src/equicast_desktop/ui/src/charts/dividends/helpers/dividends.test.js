import { describe, expect, it } from 'vitest';
import {
  defaultPeriod,
  longDate,
  money,
  niceScale,
  periodsFor,
  shortDate,
  today,
  totalsByYear,
  valuation,
  withinPeriod,
} from './dividends.js';

describe('formatters', () => {
  it('formats money with a currency symbol and keeps sub-cent precision', () => {
    expect(money(1.5, 'GBP')).toContain('1.50');
    expect(money(0.0123, 'GBP')).toContain('0.0123');
  });

  it('falls back to two decimals for an unknown currency code', () => {
    expect(money(2, 'not-a-currency')).toBe('2.00');
  });

  it('formats an ISO date long and short', () => {
    expect(longDate('2024-03-05')).toMatch(/5/);
    expect(longDate('2024-03-05')).toMatch(/2024/);
    expect(shortDate('2024-03-05')).toMatch(/24/);
    expect(shortDate('2024-03-05')).not.toMatch(/\b5\b/);
  });

  it("returns today's date as an ISO day", () => {
    expect(today()).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  });
});

/**
 * @param {string} date
 * @param {number} amount
 * @param {{ converted?: number | null, currency?: string }} [extra]
 */
const payment = (date, amount, extra = {}) => ({ date, amount, currency: 'USD', ...extra });

describe('valuation', () => {
  it('values payments in the target currency when every one has a rate', () => {
    const payments = [
      payment('2024-01-01', 1, { converted: 0.8 }),
      payment('2024-04-01', 2, { converted: 1.6 }),
    ];
    const worth = valuation(payments, 'GBP');
    expect(worth.currency).toBe('GBP');
    expect(worth.value(payments[1])).toBe(1.6);
    expect(worth.original(payments[0])).toEqual({ amount: 1, currency: 'USD' });
  });

  it('falls back to the amounts as paid when any rate is missing', () => {
    const payments = [payment('2024-01-01', 1, { converted: 0.8 }), payment('2024-04-01', 2)];
    const worth = valuation(payments, 'GBP');
    expect(worth.currency).toBe('USD');
    expect(worth.value(payments[0])).toBe(1);
    expect(worth.original(payments[0])).toBeNull();
  });

  it('has no original when the payment is already in the target currency', () => {
    const payments = [payment('2024-01-01', 1, { currency: 'GBP', converted: 1 })];
    expect(valuation(payments, 'GBP').original(payments[0])).toBeNull();
  });

  it('uses the target currency with no payments', () => {
    expect(valuation([], 'GBP').currency).toBe('GBP');
  });
});

describe('periodsFor', () => {
  it('offers nothing without payments', () => {
    expect(periodsFor([], '2024-06-15')).toEqual([]);
  });

  it('stops at the first period that reaches the first payment', () => {
    expect(periodsFor([payment('2024-01-01', 1)], '2024-06-15')).toEqual(['1Y']);
    expect(periodsFor([payment('2021-01-01', 1)], '2024-06-15')).toEqual(['1Y', '2Y', '3Y', '5Y']);
  });

  it('adds MAX when the record is longer than the longest period', () => {
    expect(periodsFor([payment('2010-01-01', 1)], '2024-06-15')).toEqual([
      '1Y',
      '2Y',
      '3Y',
      '5Y',
      '10Y',
      'MAX',
    ]);
  });
});

describe('defaultPeriod', () => {
  it('prefers 5Y, else the longest offered', () => {
    expect(defaultPeriod(['1Y', '2Y', '3Y', '5Y'])).toBe('5Y');
    expect(defaultPeriod(['1Y', '2Y'])).toBe('2Y');
  });
});

describe('withinPeriod', () => {
  const payments = [payment('2020-01-01', 1), payment('2023-12-01', 1), payment('2024-05-01', 1)];

  it('keeps the payments from the start of the period', () => {
    expect(withinPeriod(payments, '1Y', '2024-06-15').map((item) => item.date)).toEqual([
      '2023-12-01',
      '2024-05-01',
    ]);
  });

  it('keeps all of them for MAX', () => {
    expect(withinPeriod(payments, 'MAX', '2024-06-15')).toBe(payments);
  });
});

describe('totalsByYear', () => {
  it('adds up each calendar year, oldest first', () => {
    const payments = [
      payment('2023-03-01', 1),
      payment('2023-09-01', 2),
      payment('2024-03-01', 4),
    ];
    expect(totalsByYear(payments, (item) => item.amount)).toEqual([
      { year: '2023', total: 3 },
      { year: '2024', total: 4 },
    ]);
  });
});

describe('niceScale', () => {
  it('rounds the step to 1, 2 or 5 times a power of ten', () => {
    expect(niceScale(8)).toEqual({ step: 2, top: 8 });
    expect(niceScale(100)).toEqual({ step: 50, top: 200 });
    expect(niceScale(30)).toEqual({ step: 10, top: 40 });
  });

  it('still has a scale for nothing to show', () => {
    const { step, top } = niceScale(0);
    expect(step).toBeCloseTo(0.5);
    expect(top).toBeCloseTo(2);
  });
});
