import { describe, expect, it } from 'vitest';
import config from '../../../config/config.json';
import { buildTiles } from './buildTiles.js';

const TOP = config.heatmap.topHoldings;
const holdings = (count) =>
  Array.from({ length: count }, (_, i) => ({
    symbol: `S${i}`,
    quantity: 1,
    average_price: 1,
    value: count - i,
  }));

describe('buildTiles', () => {
  it('merges the holdings after the largest into Other', () => {
    const tiles = buildTiles(holdings(TOP + 5), {});
    expect(tiles).toHaveLength(TOP + 1);
    expect(tiles.find((t) => t.key === 'other').members).toHaveLength(5);
  });

  it('keeps a single leftover holding as itself', () => {
    const tiles = buildTiles(holdings(TOP + 1), {});
    expect(tiles).toHaveLength(TOP + 1);
    expect(tiles.some((t) => t.key === 'other')).toBe(false);
  });

  it('keeps every holding without merging', () => {
    expect(buildTiles(holdings(TOP + 5), {}, { merge: false })).toHaveLength(TOP + 5);
  });
});
