import { describe, expect, it } from 'vitest';
import { sortGoals } from './sortGoals.js';

const GOALS = [
  { id: 1, percent: 40, target_date: '2030-01-01' },
  { id: 2, percent: 90, target_date: null },
  { id: 3, percent: 10, target_date: '2027-06-01' },
];
const ids = (/** @type {{ id: number }[]} */ goals) => goals.map((goal) => goal.id);

describe('sortGoals', () => {
  it('keeps the given order', () => {
    expect(ids(sortGoals(GOALS, 'order'))).toEqual([1, 2, 3]);
  });

  it('puts the highest or lowest percent first', () => {
    expect(ids(sortGoals(GOALS, 'percent_high'))).toEqual([2, 1, 3]);
    expect(ids(sortGoals(GOALS, 'percent_low'))).toEqual([3, 1, 2]);
  });

  it('puts the earliest or latest date first, and goals with no date last', () => {
    expect(ids(sortGoals(GOALS, 'date_earliest'))).toEqual([3, 1, 2]);
    expect(ids(sortGoals(GOALS, 'date_latest'))).toEqual([1, 3, 2]);
  });

  it('does not change the list it is given', () => {
    sortGoals(GOALS, 'percent_high');
    expect(ids(GOALS)).toEqual([1, 2, 3]);
  });
});
