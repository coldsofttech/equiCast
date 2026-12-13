import { describe, expect, it } from 'vitest';
import { change, price } from './priceFormat.js';

describe('price', () => {
  it('always shows two decimals', () => {
    expect(price(5)).toBe((5).toLocaleString(undefined, { minimumFractionDigits: 2 }));
    expect(price(1.234)).toMatch(/1[.,]23$/);
  });

  it('rounds to two decimals', () => {
    expect(price(1.239)).toMatch(/1[.,]24$/);
  });
});

describe('change', () => {
  it('shows a rise with an up arrow', () => {
    expect(change(0.05)).toBe('▲ 5.0%');
  });

  it('shows a fall with a down arrow and no minus sign', () => {
    expect(change(-0.123)).toBe('▼ 12.3%');
  });

  it('treats zero as a rise', () => {
    expect(change(0)).toBe('▲ 0.0%');
  });
});
