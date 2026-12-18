/** @typedef {{ percent: number, target_date: string | null }} Goal */

/**
 * Orders goals for the Dashboard. 'order' keeps the order they came in (the user's own); goals
 * without a target date always come last when sorting by date.
 *
 * @template {Goal} T
 * @param {T[]} goals
 * @param {string} sort One of 'order', 'percent_high', 'percent_low', 'date_earliest', 'date_latest'.
 * @returns {T[]}
 */
export function sortGoals(goals, sort) {
  const direction = sort.endsWith('_high') || sort === 'date_latest' ? -1 : 1;
  switch (sort) {
    case 'percent_high':
    case 'percent_low':
      return [...goals].sort((a, b) => direction * (a.percent - b.percent));
    case 'date_earliest':
    case 'date_latest':
      return [...goals].sort((a, b) => {
        if (!a.target_date || !b.target_date) {
          return Number(!a.target_date) - Number(!b.target_date);
        }
        return direction * a.target_date.localeCompare(b.target_date);
      });
    default:
      return goals;
  }
}
