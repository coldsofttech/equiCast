import { describe, expect, it } from 'vitest';
import { FULL, fromHundredths, scaleToFull, splitEvenly, toHundredths } from './allocation.js';

const sum = (/** @type {number[]} */ parts) => parts.reduce((total, part) => total + part, 0);

describe('toHundredths', () => {
  it.each([
    ['50', 5000],
    ['33.33', 3333],
    ['0.5', 50],
    [' 100 ', 10000],
    ['0', 0],
  ])('reads %s', (text, expected) => {
    expect(toHundredths(text)).toBe(expected);
  });

  it.each(['', 'abc', '1.234', '-1', '1e2', '.5', '1,5', '1000'])('refuses "%s"', (text) => {
    expect(toHundredths(text)).toBeNull();
  });
});

describe('fromHundredths', () => {
  it('writes two decimals', () => {
    expect(fromHundredths(3333)).toBe('33.33');
    expect(fromHundredths(FULL)).toBe('100.00');
    expect(fromHundredths(5)).toBe('0.05');
  });
});

describe('scaleToFull', () => {
  it('keeps the ratios and totals exactly 100%', () => {
    expect(scaleToFull([1, 1])).toEqual([5000, 5000]);
    expect(scaleToFull([25, 25, 25])).toEqual([3333, 3333, 3334]);
  });

  it('gives the remainder to the last non-zero amount and leaves zeros at zero', () => {
    const parts = /** @type {number[]} */ (scaleToFull([1, 2, 0]));
    expect(parts[2]).toBe(0);
    expect(sum(parts)).toBe(FULL);
    expect(parts).toEqual([3333, 6667, 0]);
  });

  it('returns null when nothing is positive', () => {
    expect(scaleToFull([0, 0])).toBeNull();
    expect(scaleToFull([])).toBeNull();
  });

  it('always totals 100%', () => {
    for (const amounts of [
      [7, 11, 13],
      [0.1, 0.2, 0.3],
      [1, 1, 1, 1, 1, 1, 1],
    ]) {
      expect(sum(/** @type {number[]} */ (scaleToFull(amounts)))).toBe(FULL);
    }
  });
});

describe('splitEvenly', () => {
  it('splits into equal parts with the remainder on the last', () => {
    expect(splitEvenly(2)).toEqual([5000, 5000]);
    expect(splitEvenly(3)).toEqual([3333, 3333, 3334]);
    expect(splitEvenly(1)).toEqual([FULL]);
  });

  it('is empty for no holdings', () => {
    expect(splitEvenly(0)).toEqual([]);
  });

  it('always totals 100%', () => {
    for (let count = 1; count <= 20; count += 1) expect(sum(splitEvenly(count))).toBe(FULL);
  });
});
