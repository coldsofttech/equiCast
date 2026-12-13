// The signed-in session. The token is held in memory only, never in shared storage, so it ends
// with the window.

/** @type {string | null} */
let token = null;

/** @type {number | null} */
let userId = null;

/** @type {(() => void) | null} */
let expiredListener = null;

export const sessionToken = () => token;

/**
 * @param {string} newToken
 * @param {number} id The user the token signs in.
 */
export function startSession(newToken, id) {
  token = newToken;
  userId = id;
}

export function endSession() {
  token = null;
  userId = null;
}

/**
 * Calls a function when the API ends the session, so the app can return to sign-in.
 * @param {(() => void) | null} listener
 */
export function onSessionExpired(listener) {
  expiredListener = listener;
}

/**
 * Ends the session a request was sent with. A late answer for an earlier session is ignored.
 * @param {string | null} sentToken
 */
export function expireSession(sentToken) {
  if (sentToken === null || sentToken !== token) return;
  endSession();
  expiredListener?.();
}

/**
 * Ends the session if the API answers for a different user than the one who signed in.
 * @param {number} [id]
 */
export function checkUser(id) {
  if (id !== undefined && userId !== null && id !== userId) expireSession(token);
}
