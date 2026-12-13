import { describe, expect, it } from 'vitest';

import { chartAverage } from './chartAverage.js';

describe('chartAverage', () => {
  it('shows a pound average in pence on a pence chart', () => {
    expect(chartAverage({ averagePrice: 4.13, baseAveragePrice: null }, 'GBp')).toBeCloseTo(413);
  });

  it("uses the average in the listing's currency when there is one", () => {
    expect(chartAverage({ averagePrice: 5.2, baseAveragePrice: 4.13 }, 'GBp')).toBeCloseTo(413);
  });

  it('leaves other currencies as they are', () => {
    expect(chartAverage({ averagePrice: 100 }, 'USD')).toBe(100);
  });

  it('has nothing to show for shares not held', () => {
    expect(chartAverage(null, 'GBp')).toBeNull();
  });
});
