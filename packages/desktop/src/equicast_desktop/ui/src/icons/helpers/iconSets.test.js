import { describe, expect, it } from 'vitest';
import { ICON_COMPONENTS } from './iconRegistry.js';
import { ACCOUNT_ICONS, GOAL_ICONS, PIE_ICONS, WATCHLIST_ICONS } from './iconSets.js';

describe.each([
  ['account', ACCOUNT_ICONS],
  ['pie', PIE_ICONS],
  ['watchlist', WATCHLIST_ICONS],
  ['goal', GOAL_ICONS],
])('%s icon set', (_name, set) => {
  it('is not empty', () => {
    expect(set.length).toBeGreaterThan(0);
  });

  it('gives every entry a key and a label', () => {
    const incomplete = set.filter(({ key, label }) => !key || !label);
    expect(incomplete).toEqual([]);
  });

  it('has unique keys', () => {
    const keys = set.map(({ key }) => key);
    expect(new Set(keys).size).toBe(keys.length);
  });

  it('registers every icon', () => {
    const missing = set.map(({ key }) => key).filter((key) => !(key in ICON_COMPONENTS));
    expect(missing).toEqual([]);
  });
});
