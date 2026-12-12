import { describe, expect, it } from 'vitest';
import { percentText, roundedPercents } from './percent.js';

describe('percentText', () => {
  it('keeps a decimal for small shares and marks slivers', () => {
    expect(percentText(31.2)).toBe('31%');
    expect(percentText(3.25)).toBe('3.3%');
    expect(percentText(0.04)).toBe('<0.1%');
  });
});

describe('roundedPercents', () => {
  it('adds up to 100', () => {
    expect(roundedPercents([1, 1, 1])).toEqual([33.4, 33.3, 33.3]);
  });

  it('gives zeros without a total', () => {
    expect(roundedPercents([0, 0])).toEqual([0, 0]);
  });
});
