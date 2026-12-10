import { describe, expect, it } from 'vitest';
import { ICON_COMPONENTS } from './iconRegistry.js';
import { ACCOUNT_ICONS, GOAL_ICONS, PIE_ICONS, WATCHLIST_ICONS } from './iconSets.js';

describe('ICON_COMPONENTS', () => {
  it('keys every icon as bs: plus a Bootstrap Icons export name', () => {
    const badKeys = Object.keys(ICON_COMPONENTS).filter((key) => !/^bs:Bs[A-Z]\w*$/.test(key));
    expect(badKeys).toEqual([]);
  });

  it('maps every key to a renderable component', () => {
    const notComponents = Object.entries(ICON_COMPONENTS)
      .filter(([, component]) => typeof component !== 'function')
      .map(([key]) => key);
    expect(notComponents).toEqual([]);
  });

  it('has no icon that no set offers', () => {
    const offered = new Set(
      [...ACCOUNT_ICONS, ...PIE_ICONS, ...WATCHLIST_ICONS, ...GOAL_ICONS].map(({ key }) => key),
    );
    const unused = Object.keys(ICON_COMPONENTS).filter((key) => !offered.has(key));
    expect(unused).toEqual([]);
  });
});
