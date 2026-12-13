import { describe, expect, it } from 'vitest';
import { DAY_MS, DEFAULT_WIDTH, MARGIN, STRIP_HEIGHT } from './priceLayout.js';

describe('priceLayout', () => {
  it('counts a day as 24 hours in milliseconds', () => {
    expect(DAY_MS).toBe(24 * 60 * 60 * 1000);
  });

  it('keeps a positive plot area at the default width', () => {
    expect(DEFAULT_WIDTH - MARGIN.left - MARGIN.right).toBeGreaterThan(0);
  });

  it('has a non-negative margin on every side', () => {
    expect(Object.keys(MARGIN).sort()).toEqual(['bottom', 'left', 'right', 'top']);
    for (const size of Object.values(MARGIN)) {
      expect(size).toBeGreaterThanOrEqual(0);
    }
  });

  it('leaves the left margin wide enough for the price axis labels', () => {
    expect(MARGIN.left).toBeGreaterThan(MARGIN.right);
  });

  it('reserves room for the key-event strip', () => {
    expect(STRIP_HEIGHT).toBeGreaterThan(0);
  });
});
