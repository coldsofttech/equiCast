import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ago, bucket, clock, formatDate, greeting } from './time.js';

const NOW = new Date(2026, 11, 4, 15, 30, 0);

beforeEach(() => {
  vi.useFakeTimers();
  vi.setSystemTime(NOW);
});

afterEach(() => {
  vi.useRealTimers();
});

describe('formatDate', () => {
  it('writes an ISO date in full, in UTC', () => {
    expect(formatDate('2026-03-05')).toMatch(/5 March 2026|March 5, 2026/);
  });

  it('returns what it was given when the date is invalid', () => {
    expect(formatDate('not a date')).toBe('not a date');
  });
});

describe('ago', () => {
  it('counts minutes, hours and days', () => {
    expect(ago(NOW.getTime())).toBe('1m ago');
    expect(ago(NOW.getTime() - 5 * 60_000)).toBe('5m ago');
    expect(ago(NOW.getTime() - 3 * 3_600_000)).toBe('3h ago');
    expect(ago(NOW.getTime() - 3 * 86_400_000)).toBe('3d ago');
  });

  it('shows a date after two weeks', () => {
    expect(ago(NOW.getTime() - 20 * 86_400_000)).toMatch(/2026/);
  });
});

describe('bucket', () => {
  it('groups by recency', () => {
    expect(bucket(NOW.getTime() - 3_600_000)).toBe('Today');
    expect(bucket(NOW.getTime() - 86_400_000)).toBe('Yesterday');
    expect(bucket(NOW.getTime() - 4 * 86_400_000)).toBe('This week');
  });

  it('falls back to the month', () => {
    expect(bucket(new Date(2026, 8, 10).getTime())).toMatch(/2026/);
  });
});

describe('clock', () => {
  it('shows seconds as m:ss', () => {
    expect(clock(0)).toBe('0:00');
    expect(clock(65)).toBe('1:05');
    expect(clock(600)).toBe('10:00');
  });
});

describe('greeting', () => {
  it('follows the hour', () => {
    expect(greeting(new Date(2026, 0, 1, 8))).toBe('Good morning');
    expect(greeting(new Date(2026, 0, 1, 14))).toBe('Good afternoon');
    expect(greeting(new Date(2026, 0, 1, 19))).toBe('Good evening');
  });

  it('uses the current time by default', () => {
    expect(greeting()).toBe('Good afternoon');
  });
});
