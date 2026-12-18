// Calls to Python. Cornea serves the page and the API from one address, so paths are relative and
// its cookie is sent automatically. The API also needs the signed-in user's bearer token.
import config from '../../config/config.js';
import { rememberCardStyle } from '../../utils/cardStyle.js';
import { rememberPageSize } from '../../utils/pageSize.js';
import { forgetReads, shareRead } from './dedupe.js';
import { scheduleRead } from './scheduler.js';
import { checkUser, expireSession, sessionToken } from './session.js';

// The market data provider the signed-in user chose, sent with every request once known. Until a
// user has loaded, the API applies its own default.
/** @type {string | null} */
let marketProvider = null;

/**
 * Remembers the provider from a user the API returned, and signs out if it is not the user who
 * signed in.
 * @template {{id?: number, market_provider?: string}} T
 * @param {T} user
 * @returns {T}
 */
export function remember(user) {
  checkUser(user.id);
  marketProvider = user.market_provider ?? marketProvider;
  rememberPageSize(user);
  rememberCardStyle(user);
  return user;
}

/** @typedef {(failure: {method: string, endpoint: string, status: number}) => void} FailureListener */

/** @type {FailureListener | null} */
let failureListener = null;

/**
 * Calls a function with the method, endpoint and status of every failed call, never its body.
 * @param {FailureListener | null} listener
 */
export function onRequestFailed(listener) {
  failureListener = listener;
}

/**
 * The address of an API path. Market and Screener paths are served under `/users/me`, apart from
 * the public images. `/api/...` paths (the native bridge) live outside the versioned API and are
 * left as they are.
 * @param {string} path
 */
export function apiUrl(path) {
  if (config.api.unversionedPrefixes.some((prefix) => path.startsWith(prefix))) return path;
  const { marketPrefix, publicMarketPaths } = config.api;
  const userScoped =
    path.startsWith(`${marketPrefix}/`) &&
    !publicMarketPaths.some((prefix) => path.startsWith(prefix));
  return config.api.basePath + (userScoped ? '/users/me' : '') + path;
}

let pending = 0;

/** How many calls to the API are on their way, so a page can wait for a quiet moment. */
export function pendingRequests() {
  return pending;
}

/**
 * @param {string} path
 * @param {RequestInit} [options]
 */
export async function request(path, options) {
  pending += 1;
  try {
    // Reads queue behind a cap, stop when the page is left and share an identical read already on
    // its way; saves go straight out, and reads after one start fresh.
    if ((options?.method ?? 'GET') === 'GET') {
      const key = `${sessionToken()}|${marketProvider}|${apiUrl(path)}`;
      return await shareRead(
        key,
        (signal) => scheduleRead((own) => send(path, { ...options, signal: own }), signal),
        options?.signal,
      );
    }
    forgetReads();
    return await send(path, options);
  } finally {
    pending -= 1;
  }
}

/**
 * @param {string} path
 * @param {RequestInit} [options]
 */
async function send(path, options) {
  const method = options?.method ?? 'GET';
  const url = apiUrl(path);
  const endpoint = url.split('?')[0];
  const token = url.startsWith(config.api.basePath) ? sessionToken() : null;
  let response;
  try {
    response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(marketProvider ? { [config.api.marketProviderHeader]: marketProvider } : {}),
      },
      ...options,
    });
  } catch (err) {
    if (err?.name !== 'AbortError') failureListener?.({ method, endpoint, status: 0 });
    throw err;
  }
  if (response.status === 204 || response.status === 202) return null;
  const body = await response.json();
  if (!response.ok) {
    // A wrong password is also a 401; only an ended session asks for a bearer token.
    if (response.status === 401 && response.headers?.get('WWW-Authenticate') === 'Bearer') {
      expireSession(token);
    }
    // Endpoint and status only: never the body, which may hold credentials.
    failureListener?.({ method, endpoint, status: response.status });
    throw new Error(body.detail || body.error || `Request failed (${response.status})`);
  }
  return body;
}
