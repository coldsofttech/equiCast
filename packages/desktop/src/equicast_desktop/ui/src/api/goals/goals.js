// Calls to the goals: the targets, what funds them and how far they have got.
import { request } from '../core/api.js';

const BASE = '/users/me/goals';

/** @param {string} method @param {unknown} [body] */
const send = (method, body) => ({
  method,
  ...(body === undefined ? {} : { body: JSON.stringify(body) }),
});

export const listGoals = () => request(BASE);

/** @param {number | string} id */
export const getGoal = (id) => request(`${BASE}/${id}`);

/** @param {object} details */
export const createGoal = (details) => request(BASE, send('POST', details));

/** @param {number} id @param {object} changes */
export const updateGoal = (id, changes) => request(`${BASE}/${id}`, send('PATCH', changes));

/** @param {number} id @param {object[]} sources */
export const setGoalSources = (id, sources) =>
  request(`${BASE}/${id}/sources`, send('PUT', { sources }));

/** @param {number} id */
export const deleteGoal = (id) => request(`${BASE}/${id}`, send('DELETE'));

/** @param {number[]} ids */
export const reorderGoals = (ids) => request(`${BASE}/order`, send('PUT', { ids }));

/** @param {number} id @param {boolean} archived */
export const setGoalArchived = (id, archived) =>
  request(`${BASE}/${id}/archive`, send(archived ? 'PUT' : 'DELETE'));

/** @param {number} id */
export const reopenGoal = (id) => request(`${BASE}/${id}/reopen`, send('POST'));
