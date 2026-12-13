// What the source picker holds, what it sends and when shares pass the whole.

/** @typedef {{ share_type: 'percent' | 'amount', share_value: string }} Share */

/** @param {'account' | 'pie'} kind @param {number} id */
export const sourceKey = (kind, id) => `${kind}:${id}`;

/** The picker's starting state. @param {import('../../../utils/goals.js').GoalSource[]} [sources] */
export const toSelection = (sources = []) =>
  Object.fromEntries(
    sources.map((source) => [
      source.pie_id === null
        ? sourceKey('account', source.account_id)
        : sourceKey('pie', source.pie_id),
      { share_type: source.share_type, share_value: String(source.share_value) },
    ]),
  );

/** What the API takes. @param {Record<string, Share>} selection */
export const toSources = (selection) =>
  Object.entries(selection).map(([key, share]) => {
    const [kind, id] = key.split(':');
    return {
      [`${kind}_id`]: Number(id),
      share_type: share.share_type,
      share_value: Number(share.share_value),
    };
  });

/**
 * The percentage of an account or pie that other active goals already claim.
 *
 * @param {import('../../../utils/goals.js').Goal[]} goals
 * @param {string} key
 * @param {number} [goalId] The goal being edited, which is left out.
 */
export const claimedElsewhere = (goals, key, goalId) =>
  goals
    .filter((goal) => goal.status === 'active' && goal.id !== goalId)
    .reduce((total, goal) => {
      const share = new Map(Object.entries(toSelection(goal.sources))).get(key);
      return share?.share_type === 'percent' ? total + Number(share.share_value) : total;
    }, 0);
