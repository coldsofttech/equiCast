// Which goals the page shows, in what order, and where a drag leaves them.

import { purposeLabel } from '../../../utils/goals.js';

/** @typedef {import('../../../utils/goals.js').Goal} Goal */
/** @typedef {{ key: string, ascending: boolean }} GoalSort */
/** @typedef {{ search: string, status: string, purpose: string, source: string, minProgress: string,
 *   maxProgress: string, from: string, to: string, showClosed: boolean }} GoalFilterValues */

/** @type {GoalFilterValues} */
export const NO_FILTERS = {
  search: '',
  status: '',
  purpose: '',
  source: '',
  minProgress: '',
  maxProgress: '',
  from: '',
  to: '',
  showClosed: false,
};

/** The user's own order, the only one in which goals can be dragged. */
export const MY_ORDER = { key: 'position', ascending: true };

const COMPARE = new Map([
  ['position', (a, b) => a.position - b.position],
  ['name', (a, b) => a.name.localeCompare(b.name)],
  ['purpose', (a, b) => purposeLabel(a).localeCompare(purposeLabel(b))],
  ['progress', (a, b) => a.percent - b.percent],
  ['target_amount', (a, b) => a.target_amount - b.target_amount],
  // A goal without a date counts as the furthest away.
  ['target_date', (a, b) => (a.target_date ?? '9999').localeCompare(b.target_date ?? '9999')],
  ['status', (a, b) => a.status.localeCompare(b.status)],
]);

/**
 * The sort after a column header is clicked: progress starts from the highest, the rest from the
 * lowest, and a second click turns it round.
 *
 * @param {GoalSort} sort
 * @param {string} key
 */
export const nextSort = (sort, key) => ({
  key,
  ascending: sort.key === key ? !sort.ascending : key !== 'progress',
});

/** @param {import('../../../utils/goals.js').GoalSource} source */
const sourceKey = ({ account_id: account, pie_id: pie }) =>
  pie === null ? `account:${account}` : `pie:${pie}`;

/**
 * The accounts and pies that fund any of the goals, as [value, label] pairs.
 *
 * @param {Goal[]} goals
 * @returns {[string, string][]}
 */
export const fundingOptions = (goals) =>
  [
    ...new Map(
      goals
        .flatMap((goal) => goal.sources)
        .map((source) => [
          sourceKey(source),
          source.pie_id === null ? source.name : `${source.name} (pie)`,
        ]),
    ),
  ].sort((a, b) => a[1].localeCompare(b[1]));

/**
 * Achieved and archived goals are left out unless asked for, or picked as the status.
 *
 * @param {Goal[]} goals
 * @param {GoalFilterValues} filters
 * @param {GoalSort} sort
 */
export function visibleGoals(goals, filters, sort) {
  const { search, status, purpose, source, minProgress, maxProgress, from, to } = filters;
  const text = search.trim().toLowerCase();
  const compare = COMPARE.get(sort.key) ?? COMPARE.get('position');
  const direction = sort.ascending ? 1 : -1;
  return goals
    .filter((goal) =>
      status ? goal.status === status : filters.showClosed || goal.status === 'active',
    )
    .filter((goal) => !text || goal.name.toLowerCase().includes(text))
    .filter((goal) => !purpose || goal.purpose === purpose)
    .filter((goal) => !source || goal.sources.some((item) => sourceKey(item) === source))
    .filter((goal) => minProgress === '' || goal.percent >= Number(minProgress))
    .filter((goal) => maxProgress === '' || goal.percent <= Number(maxProgress))
    .filter((goal) => !from || (goal.target_date !== null && goal.target_date >= from))
    .filter((goal) => !to || (goal.target_date !== null && goal.target_date <= to))
    .sort((a, b) => direction * compare(a, b));
}

/**
 * Every goal's id after the visible ones were rearranged: hidden goals keep their places.
 *
 * @param {number[]} all
 * @param {number[]} visible The visible ids in their new order.
 */
export function mergeOrder(all, visible) {
  const shown = new Set(visible);
  const next = [...visible];
  return all.map((id) => (shown.has(id) ? next.shift() : id));
}
