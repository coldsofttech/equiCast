import { afterEach, describe, expect, it, vi } from 'vitest';
import { renderHook } from '@testing-library/react';
import config from '../../../config/config.js';
import { useAccountCount } from './useAccountCount.js';

const { accountCounts, accountBreakpoints } = config.dashboard;

/** @param {string[]} matching Queries that match. */
function mockWidth(matching) {
  window.matchMedia = /** @type {any} */ (
    vi.fn((/** @type {string} */ query) => ({
      matches: matching.includes(query),
      addEventListener: () => {},
      removeEventListener: () => {},
    }))
  );
}

describe('useAccountCount', () => {
  const original = window.matchMedia;
  afterEach(() => {
    window.matchMedia = original;
  });

  it.each([
    ['narrow', [], accountCounts.narrow],
    ['medium', [accountBreakpoints.medium], accountCounts.medium],
    ['wide', [accountBreakpoints.medium, accountBreakpoints.wide], accountCounts.wide],
  ])('shows the %s count', (_name, matching, expected) => {
    mockWidth(matching);
    expect(renderHook(() => useAccountCount()).result.current).toBe(expected);
  });

  it('keeps the counts between 3 and 5', () => {
    expect(Object.values(accountCounts).every((n) => n >= 3 && n <= 5)).toBe(true);
  });
});
