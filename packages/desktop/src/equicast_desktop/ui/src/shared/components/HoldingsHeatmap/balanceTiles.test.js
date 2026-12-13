import { describe, expect, it } from 'vitest';
import config from '../../../config/config.json';
import { balanceTiles } from './balanceTiles.js';

describe('balanceTiles', () => {
  it('sizes tiles by the square root of value', () => {
    const [big, small] = balanceTiles([{ value: 900 }, { value: 100 }]);
    expect(big.value).toBeCloseTo(0.75);
    expect(small.value).toBeCloseTo(0.25);
  });

  it('gives a tiny holding the minimum share', () => {
    const sized = balanceTiles([{ value: 1e9 }, { value: 1 }]);
    expect(sized[1].value).toBe(config.heatmap.minTileShare);
    expect(sized[0].value + sized[1].value).toBeCloseTo(1);
  });
});
