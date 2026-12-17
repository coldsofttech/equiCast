import { describe, expect, it } from 'vitest';
import { industryRows } from './industryRows.js';

const sectors = /** @type {any[]} */ ([
  {
    industries: [
      { name: 'Software', value: 60 },
      { name: 'Banks', value: 10 },
    ],
  },
  {
    industries: [
      { name: 'Software', value: 20 },
      { name: 'Insurance', value: 10 },
    ],
  },
]);

describe('industryRows', () => {
  it('merges industries across sectors, largest first, as shares of the whole', () => {
    expect(industryRows(sectors)).toEqual([
      { name: 'Software', percent: 80, rounded_percent: 80 },
      { name: 'Banks', percent: 10, rounded_percent: 10 },
      { name: 'Insurance', percent: 10, rounded_percent: 10 },
    ]);
  });

  it('breaks ties by name', () => {
    const names = industryRows(sectors).map((row) => row.name);
    expect(names.slice(1)).toEqual(['Banks', 'Insurance']);
  });

  it('rounds so the shares add up to 100', () => {
    const rows = industryRows(
      /** @type {any[]} */ ([{ industries: ['A', 'B', 'C'].map((name) => ({ name, value: 1 })) }]),
    );
    expect(rows.reduce((sum, row) => sum + (row.rounded_percent ?? 0), 0)).toBeCloseTo(100);
  });

  it('is empty without sectors', () => {
    expect(industryRows([])).toEqual([]);
  });
});
