import { describe, expect, it } from 'vitest';
import { MY_ORDER, NO_FILTERS, fundingOptions, nextSort, visibleGoals } from './view.js';

const goal = (id, percent, date, sources = []) => ({
  id,
  name: `Goal ${id}`,
  status: 'active',
  purpose: 'holiday',
  position: id,
  percent,
  target_date: date,
  sources,
});
const isa = { account_id: 1, pie_id: null, name: 'ISA' };
const tech = { account_id: null, pie_id: 1, name: 'Tech' };
const goals = [goal(1, 20, '2027-01-01', [isa]), goal(2, 80, null, [tech])];
const ids = (filters, sort = MY_ORDER) =>
  visibleGoals(goals, { ...NO_FILTERS, ...filters }, sort).map(({ id }) => id);

describe('goal view', () => {
  it('filters by funding, progress and target date', () => {
    expect(ids({ source: 'pie:1' })).toEqual([2]);
    expect(ids({ minProgress: '50' })).toEqual([2]);
    expect(ids({ maxProgress: '50' })).toEqual([1]);
    expect(ids({ from: '2026-01-01' })).toEqual([1]);
  });

  it('lists what funds the goals', () => {
    expect(fundingOptions(goals)).toEqual([
      ['account:1', 'ISA'],
      ['pie:1', 'Tech (pie)'],
    ]);
  });

  it('starts progress from the highest and turns round on a second click', () => {
    const first = nextSort(MY_ORDER, 'progress');
    expect(ids({}, first)).toEqual([2, 1]);
    expect(ids({}, nextSort(first, 'progress'))).toEqual([1, 2]);
  });
});
