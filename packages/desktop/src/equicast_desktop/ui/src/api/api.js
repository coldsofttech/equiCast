// Calls to Python. Cornea serves the page and the API from one address, so paths are relative and
// the session cookie is sent automatically.

// The market data provider the signed-in user chose, sent with every request.
let marketProvider = 'yahoo_finance';

/**
 * Remembers the provider from a user the API returned.
 * @template {{market_provider?: string}} T
 * @param {T} user
 * @returns {T}
 */
function remember(user) {
  marketProvider = user.market_provider ?? marketProvider;
  return user;
}

/** @type {((failure: {method: string, endpoint: string, status: number}) => void) | null} */
let failureListener = null;

/**
 * Calls a function with the method, endpoint and status of every failed call, never its body.
 * @param {typeof failureListener} listener
 */
export function onRequestFailed(listener) {
  failureListener = listener;
}

/**
 * Sends one UI log entry. Not through request(): a failing log call must not report itself.
 * @param {{level: string, message: string, source?: string, stack?: string}} entry
 */
export async function postLog(entry) {
  await fetch('/api/v1/logs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(entry),
  });
}

/**
 * @param {string} path
 * @param {RequestInit} [options]
 */
async function request(path, options) {
  const method = options?.method ?? 'GET';
  const endpoint = path.split('?')[0];
  let response;
  try {
    response = await fetch(path, {
      headers: { 'Content-Type': 'application/json', 'X-Market-Provider': marketProvider },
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

/** Native action registered in Python: returns the app name and version. */
export async function appInfo() {
  const body = await request('/api/bridge/app_info', { method: 'POST', body: '{}' });
  if (!body.available) throw new Error(body.reason || 'Not available here');
  return body.result;
}

export const authStatus = () => request('/api/v1/auth/status');

/**
 * @param {string} username
 * @param {string} password
 * @param {{question: number, answer: string}[]} [recovery] One security answer per question set.
 */
export const register = (username, password, recovery) =>
  request('/api/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify({ username, password, recovery }),
  }).then(remember);

/** The 3 sets of security questions an account picks from. */
export const recoveryQuestions = () => request('/api/v1/auth/recovery/questions');

/** @param {string} username The questions this account chose. */
export const recoveryPrompt = (username) =>
  request(`/api/v1/auth/recovery/${encodeURIComponent(username)}`);

/**
 * @param {string} username
 * @param {string[]} answers
 */
export const verifyRecovery = (username, answers) =>
  request('/api/v1/auth/recovery/verify', {
    method: 'POST',
    body: JSON.stringify({ username, answers }),
  });

/**
 * @param {string} username
 * @param {string[]} answers
 * @param {string} newPassword
 */
export const resetPassword = (username, answers, newPassword) =>
  request('/api/v1/auth/recovery/reset', {
    method: 'POST',
    body: JSON.stringify({ username, answers, new_password: newPassword }),
  });

/** @param {number} id The question picked in each set, or an empty list. */
export const getRecovery = (id) => request(`/api/v1/users/${id}/recovery`);

/**
 * @param {number} id
 * @param {{question: number, answer: string}[]} recovery
 */
export const setRecovery = (id, recovery) =>
  request(`/api/v1/users/${id}/recovery`, {
    method: 'PUT',
    body: JSON.stringify({ recovery }),
  });

/**
 * @param {string} username
 * @param {string} password
 */
export const login = (username, password) =>
  request('/api/v1/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  }).then(remember);

/**
 * @param {number} id
 * @param {{username: string, first_name: string, last_name: string, picture: string | null}} profile
 */
export const updateProfile = (id, profile) =>
  request(`/api/v1/users/${id}/profile`, {
    method: 'PUT',
    body: JSON.stringify(profile),
  });

/**
 * @param {number} id
 * @param {{currency: string, transaction_type: string, tax_residency: string, income_tax_band: string, news_days: number, market_provider: string}} settings
 */
export const updateSettings = (id, settings) =>
  request(`/api/v1/users/${id}/settings`, {
    method: 'PUT',
    body: JSON.stringify(settings),
  }).then(remember);

/** The currencies (code, name and symbol) an account can choose. */
export const settingsOptions = () => request('/api/v1/settings/options');

/** @param {number} userId */
export const listAccounts = (userId) => request(`/api/v1/users/${userId}/accounts`);

/**
 * @param {number} userId
 * @param {{name: string, description: string, account_type: string, vendor: string, icon: string | null}} account
 */
export const createAccount = (userId, account) =>
  request(`/api/v1/users/${userId}/accounts`, {
    method: 'POST',
    body: JSON.stringify(account),
  });

/**
 * @param {number} id
 * @param {string} currentPassword
 * @param {string} newPassword
 */
export const changePassword = (id, currentPassword, newPassword) =>
  request(`/api/v1/users/${id}/password`, {
    method: 'PUT',
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  });

/**
 * @param {number} id
 * @param {string} password
 */
export const deleteAccount = (id, password) =>
  request(`/api/v1/users/${id}`, {
    method: 'DELETE',
    body: JSON.stringify({ password }),
  });

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const getAccount = (userId, accountId) =>
  request(`/api/v1/users/${userId}/accounts/${accountId}`);

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {{name: string, description: string, account_type: string, vendor: string, icon: string | null}} account
 */
export const updateAccount = (userId, accountId, account) =>
  request(`/api/v1/users/${userId}/accounts/${accountId}`, {
    method: 'PUT',
    body: JSON.stringify(account),
  });

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const removeAccount = (userId, accountId) =>
  request(`/api/v1/users/${userId}/accounts/${accountId}`, { method: 'DELETE' });

/** @param {string} query A ticker or name. */
export const searchMarket = (query) =>
  request(`/api/v1/market/search?q=${encodeURIComponent(query)}`);

/** @param {URLSearchParams} params Screener filters, sort and page. */
export const screenMarket = (params) => request(`/api/v1/market/screener?${params}`);

/**
 * @param {string} type What is screened, such as ETF.
 * @param {string} [region] A country code, to list only its exchanges.
 */
export const getScreenerExchanges = (type, region) =>
  request(
    `/api/v1/market/screener/exchanges?type=${type}${region ? `&region=${encodeURIComponent(region)}` : ''}`,
  );

/** The sectors stocks are in, with how many stocks each has. */
export const getScreenerSectors = () => request('/api/v1/market/screener/sectors');

/**
 * The industries stocks are in, with how many stocks each has.
 * @param {string} [sector] Only this sector's industries.
 */
export const getScreenerIndustries = (sector) =>
  request(
    `/api/v1/market/screener/industries${sector ? `?sector=${encodeURIComponent(sector)}` : ''}`,
  );

/** Whether the Screener's data is refreshing, how far along, and when it last finished. */
export const getScreenerStatus = () => request('/api/v1/market/screener/status');

/** @param {number} threads How many requests to the data vendor run at once; 0 is one after another. */
export const setScreenerThreads = (threads) =>
  request('/api/v1/market/screener/threads', { method: 'PUT', body: JSON.stringify({ threads }) });

/** Starts refreshing the Screener's data in the background. */
export const refreshScreener = () => request('/api/v1/market/screener/refresh', { method: 'POST' });

/** @param {'daily'|'weekly'|'manual'} mode When the Screener's data refreshes on its own. */
export const setScreenerRefreshMode = (mode) =>
  request('/api/v1/market/screener/refresh-mode', { method: 'PUT', body: JSON.stringify({ mode }) });

/**
 * @param {string} query The symbol searched for.
 * @param {string} [type] What was being searched, such as ETF.
 * Returns a prefilled GitHub issue for asking the community to add it.
 */
export const getTickerRequest = (query, type) =>
  request(
    `/api/v1/market/ticker-request?q=${encodeURIComponent(query)}${type ? `&type=${type}` : ''}`,
  );

/** @param {string} symbol A ticker. */
export const getInstrument = (symbol) =>
  request(`/api/v1/market/instruments/${encodeURIComponent(symbol)}`);

/** @param {string} symbol A ticker. */
export const getCagr = (symbol) =>
  request(`/api/v1/market/instruments/${encodeURIComponent(symbol)}/cagr`);

/** @param {string} symbol A ticker. */
export const getHistory = (symbol) =>
  request(`/api/v1/market/instruments/${encodeURIComponent(symbol)}/history`);

/** @param {string} symbol A ticker. */
export const getIntraday = (symbol, interval = '1h') =>
  request(`/api/v1/market/instruments/${encodeURIComponent(symbol)}/intraday?interval=${interval}`);

/** @param {string} symbol A ticker. */
export const getStats = (symbol) =>
  request(`/api/v1/market/instruments/${encodeURIComponent(symbol)}/stats`);

/** @param {string} symbol A ticker. */
export const getProfile = (symbol) =>
  request(`/api/v1/market/instruments/${encodeURIComponent(symbol)}/profile`);

/** @param {string} symbol A ticker. */
export const getMarketStatus = (symbol) =>
  request(`/api/v1/market/instruments/${encodeURIComponent(symbol)}/market-status`);

/**
 * @param {string} symbol A ticker.
 * @param {number} minutes How often the API refreshes the price.
 */
export const getLiveQuote = (symbol, minutes) =>
  request(
    `/api/v1/market/instruments/${encodeURIComponent(symbol)}/live?refresh_minutes=${minutes}`,
  );

/** @param {string} symbol A ticker. */
export const getPressure = (symbol) =>
  request(`/api/v1/market/instruments/${encodeURIComponent(symbol)}/pressure`);

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const listHoldings = (userId, accountId) =>
  request(`/api/v1/users/${userId}/accounts/${accountId}/holdings`);

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {{ticker: string, name: string, exchange: string, instrument_type: string, website: string}} holding
 */
export const createHolding = (userId, accountId, holding) =>
  request(`/api/v1/users/${userId}/accounts/${accountId}/holdings`, {
    method: 'POST',
    body: JSON.stringify(holding),
  });

/**
 * @param {number} userId
 * @param {number} accountId
 */
export const listPies = (userId, accountId) =>
  request(`/api/v1/users/${userId}/accounts/${accountId}/pies`);

/**
 * @param {number} userId
 * @param {number} accountId
 * @param {{name: string, description: string, icon: string | null}} pie
 */
export const createPie = (userId, accountId, pie) =>
  request(`/api/v1/users/${userId}/accounts/${accountId}/pies`, {
    method: 'POST',
    body: JSON.stringify(pie),
  });

/** Deletes the market and Screener data kept on this computer. */
export const resetCache = () => request('/api/v1/market/cache', { method: 'DELETE' });

/**
 * @param {string} symbol A ticker.
 * @param {number} days How many days back to look.
 */
export const getNews = (symbol, days) =>
  request(`/api/v1/market/instruments/${encodeURIComponent(symbol)}/news?days=${days}`);

/**
 * The earnings, analyst rating changes and splits of an instrument, oldest first.
 * @param {string} symbol A ticker.
 */
export const getEvents = (symbol) =>
  request(`/api/v1/market/instruments/${encodeURIComponent(symbol)}/events`);

/**
 * The dividends paid per share, oldest first, each valued in a currency at the rate on its date.
 * @param {string} symbol A ticker.
 * @param {string} currency The currency to value payments in, such as GBP.
 */
export const getDividends = (symbol, currency) =>
  request(
    `/api/v1/market/instruments/${encodeURIComponent(symbol)}/dividends?currency=${encodeURIComponent(currency)}`,
  );

/**
 * The ISIN of a security: the user's own, the community's or the vendor's.
 * @param {number} userId
 * @param {string} symbol A ticker.
 * @param {{exchange?: string, name?: string, instrument_type?: string}} [instrument]
 */
export const getIsin = (userId, symbol, instrument = {}) => {
  const query = new URLSearchParams(
    Object.entries(instrument).filter(([, value]) => value),
  ).toString();
  return request(
    `/api/v1/users/${userId}/isin/${encodeURIComponent(symbol)}${query ? `?${query}` : ''}`,
  );
};

/**
 * Stores the user's own ISIN. With `report`, the answer carries a link to a prefilled GitHub issue
 * suggesting it to the community.
 * @param {number} userId
 * @param {string} symbol A ticker.
 * @param {string} exchange
 * @param {string} isin
 * @param {{report?: boolean, name?: string, instrument_type?: string}} [options]
 */
export const setIsin = (userId, symbol, exchange, isin, options = {}) =>
  request(`/api/v1/users/${userId}/isin/${encodeURIComponent(symbol)}`, {
    method: 'PUT',
    body: JSON.stringify({ isin, exchange, ...options }),
  });

/**
 * @param {number} userId
 * @param {string} symbol A ticker.
 * @param {string} exchange
 */
export const clearIsin = (userId, symbol, exchange) =>
  request(
    `/api/v1/users/${userId}/isin/${encodeURIComponent(symbol)}?exchange=${encodeURIComponent(exchange)}`,
    { method: 'DELETE' },
  );

/** Fetches the community's ISIN list again; resolves to whether a newer one was stored. */
export const refreshCommunityIsins = () =>
  request('/api/v1/isin/community/refresh', { method: 'POST' });

/** The level the app logs at, and the levels that can be chosen. */
export const getLogLevel = () => request('/api/v1/logs/level');

/** @param {'WARNING' | 'INFO' | 'DEBUG'} level */
export const setLogLevel = (level) =>
  request('/api/v1/logs/level', { method: 'PUT', body: JSON.stringify({ level }) });

/** Deletes the log files' backups and empties the active ones. */
export const deleteLogs = () => request('/api/v1/logs', { method: 'DELETE' });
