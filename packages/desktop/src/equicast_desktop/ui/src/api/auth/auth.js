// Calls to the sign-in, registration and password recovery endpoints.
import { remember, request } from '../core/api.js';
import { endSession, startSession } from '../core/session.js';

export const authStatus = () => request('/auth/status');

/**
 * @param {string} username
 * @param {string} password
 * @param {{question: number, answer: string}[]} [recovery] One security answer per question set.
 */
export const register = (username, password, recovery) =>
  request('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ username, password, recovery }),
  }).then(() => login(username, password));

/** The 3 sets of security questions an account picks from. */
export const recoveryQuestions = () => request('/auth/recovery/questions');

/** @param {string} username The questions this account chose. */
export const recoveryPrompt = (username) =>
  request(`/auth/recovery/${encodeURIComponent(username)}`);

/**
 * @param {string} username
 * @param {string[]} answers
 */
export const verifyRecovery = (username, answers) =>
  request('/auth/recovery/verify', {
    method: 'POST',
    body: JSON.stringify({ username, answers }),
  });

/**
 * @param {string} username
 * @param {string[]} answers
 * @param {string} newPassword
 */
export const resetPassword = (username, answers, newPassword) =>
  request('/auth/recovery/reset', {
    method: 'POST',
    body: JSON.stringify({ username, answers, new_password: newPassword }),
  });

/**
 * @param {string} username
 * @param {string} password
 */
export const login = (username, password) =>
  request('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  }).then(({ token, user }) => {
    startSession(token, user.id);
    return remember(user);
  });

/** Ends the session here at once, and tells the API to forget its token. */
export function logout() {
  const done = request('/auth/logout', { method: 'POST' });
  endSession();
  return done;
}
