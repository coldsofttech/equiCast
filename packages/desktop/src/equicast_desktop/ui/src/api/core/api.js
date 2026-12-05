// Calls to Python. Cornea serves the page and the API from one address, so paths are relative and
// the session cookie is sent automatically.
import config from '../../config/config.json';

// The market data provider the signed-in user chose, sent with every request once known. Until a
// user has loaded, the API applies its own default.
/** @type {string | null} */
let marketProvider = null;

// The signed-in user's id. Market and Screener data is kept per user, so their paths are served
// under `/users/{id}`.
/** @type {number | null} */
let userId = null;

/**
 * Remembers the provider and id from a user the API returned.
 * @template {{id?: number, market_provider?: string}} T
 * @param {T} user
 * @returns {T}
 */
export function remember(user) {
  marketProvider = user.market_provider ?? marketProvider;
  userId = user.id ?? userId;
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
 * The address of an API path such as `/market/news`, which is served under the signed-in user. `/auth` and `/api/...` paths (the native
 * bridge) live outside the versioned API and are left as they are.
 * @param {string} path
 */
export function apiUrl(path) {
  if (config.api.unversionedPrefixes.some((prefix) => path.startsWith(prefix))) return path;
  const { marketPrefix, publicMarketPaths } = config.api;
  const userScoped =
    userId !== null &&
    path.startsWith(`${marketPrefix}/`) &&
    !publicMarketPaths.some((prefix) => path.startsWith(prefix));
  return config.api.basePath + (userScoped ? `/users/${userId}` : '') + path;
}

/**
 * @param {string} path
 * @param {RequestInit} [options]
 */
export async function request(path, options) {
  const method = options?.method ?? 'GET';
  const url = apiUrl(path);
  const endpoint = url.split('?')[0];
  let response;
  try {
    response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...(marketProvider ? { [config.api.marketProviderHeader]: marketProvider } : {}),
      },
      ...options,
    });
  } catch (err) {
    failureListener?.({ method, endpoint, status: 0 });
    throw err;
  }
  if (response.status === 204 || response.status === 202) return null;
  const body = await response.json();
  if (!response.ok) {
    // Endpoint and status only: never the body, which may hold credentials.
    failureListener?.({ method, endpoint, status: response.status });
    throw new Error(body.detail || body.error || `Request failed (${response.status})`);
  }
  return body;
}
