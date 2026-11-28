import { describe, expect, it } from 'vitest';
import { ACCOUNT_ICONS, PIE_ICONS } from './icons.jsx';
import { ICON_COMPONENTS } from './iconRegistry.js';

describe('icon sets', () => {
  it.each([
    ['account', ACCOUNT_ICONS],
    ['pie', PIE_ICONS],
  ])('registers every icon in the %s set', (_name, set) => {
    const missing = set.map(({ key }) => key).filter((key) => !ICON_COMPONENTS[key]);
    expect(missing).toEqual([]);
  });
});
