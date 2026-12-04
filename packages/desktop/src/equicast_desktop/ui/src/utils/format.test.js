import { describe, expect, it } from 'vitest';
import {
  MINOR_UNITS,
  formatCompact,
  formatPrice,
  formatSize,
  oneDecimal,
  percent,
  ratio,
} from './format.js';

describe('formatPrice', () => {
  it('shows a price in its currency, and a code Intl does not know as plain text', () => {
    expect(formatPrice(12.5, 'USD')).toContain('12.50');
    expect(formatPrice(250.123, 'GBp')).toBe('250.12 GBp');
    expect(formatPrice(null, 'USD')).toBe('—');
    expect(formatPrice(1.5, 'NOPE')).toBe('1.50 NOPE');
  });

  it('shows up to four decimals under 1', () => {
    expect(formatPrice(0.1234, 'USD')).toContain('0.1234');
  });

  it('lists pence and similar minor units', () => {
    expect(MINOR_UNITS.has('GBX')).toBe(true);
    expect(MINOR_UNITS.has('USD')).toBe(false);
  });
});

describe('formatSize and formatCompact', () => {
  it('shortens a size in dollars', () => {
    expect(formatSize(2.4e12)).toMatch(/2\.4\s?T/i);
    expect(formatSize(null)).toBe('—');
  });

  it('shortens a plain number', () => {
    expect(formatCompact(1500)).toMatch(/1\.5\s?K/i);
    expect(formatCompact(null)).toBe('—');
  });
});

describe('percent, ratio and oneDecimal', () => {
  it('formats a fraction as a percentage', () => {
    expect(percent(0.12345)).toBe('12.35%');
    expect(oneDecimal(0.12345)).toBe('12.3%');
  });

  it('formats a ratio to two decimals', () => {
    expect(ratio(18.456)).toBe('18.46');
  });
});
