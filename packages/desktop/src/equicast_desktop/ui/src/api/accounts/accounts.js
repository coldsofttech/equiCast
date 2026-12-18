// Calls to a user's accounts and the holdings and pies inside them.
import { request } from '../core/api.js';

export const listAccounts = () => request(`/users/me/accounts`);

/**
 * One page of accounts, valued, with how many there are in all.
 *
 * @param {number} page From 1.
 * @param {number} size
 * @param {string} [sort] The column to sort all accounts by.
 * @param {'asc' | 'desc'} [order]
 */
export const listAccountsPage = (page, size, sort, order) => {
  const query = new URLSearchParams({ page: String(page), size: String(size) });
  if (sort) {
    query.set('sort', sort);
    query.set('order', order || 'asc');
  }
  return request(`/users/me/accounts/page?${query}`);
};

/**
 * @param {{name: string, description: string, account_type: string, vendor: string, icon: string | null}} account
 */
export const createAccount = (account) =>
  request(`/users/me/accounts`, {
    method: 'POST',
    body: JSON.stringify(account),
  });

/**
 * An account's own details (name, description, type, vendor, icon), with nothing valued.
 *
 * @param {number} accountId
 */
export const getAccountInfo = (accountId) => request(`/users/me/accounts/${accountId}/info`);

/**
 * An account's value, invested, profit or loss, holdings count and income, from stored prices.
 *
 * @param {number} accountId
 */
export const getAccountMetrics = (accountId) => request(`/users/me/accounts/${accountId}/metrics`);

/**
 * How many pies and direct holdings an account has, its best and worst holding and pie, and its
 * realised and unrealised profit, from stored prices.
 *
 * @param {number} accountId
 */
export const getAccountMetricDetails = (accountId) =>
  request(`/users/me/accounts/${accountId}/metrics/details`);

/**
 * @param {number} accountId
 */
export const getAccount = (accountId) => request(`/users/me/accounts/${accountId}`);

/**
 * @param {number} accountId
 * @param {{name: string, description: string, account_type: string, vendor: string, icon: string | null}} account
 */
export const updateAccount = (accountId, account) =>
  request(`/users/me/accounts/${accountId}`, {
    method: 'PUT',
    body: JSON.stringify(account),
  });

/**
 * @param {number} accountId
 */
export const removeAccount = (accountId) =>
  request(`/users/me/accounts/${accountId}`, { method: 'DELETE' });

/**
 * @param {number} accountId
 */
export const listHoldings = (accountId) => request(`/users/me/accounts/${accountId}/holdings`);

/**
 * Remove a holding kept directly in an account, with its trades.
 * @param {number} accountId
 * @param {string} ticker
 */
export const deleteHolding = (accountId, ticker) =>
  request(`/users/me/accounts/${accountId}/holdings/${encodeURIComponent(ticker)}`, {
    method: 'DELETE',
  });

/**
 * @param {number} accountId
 * @param {{ticker: string, name: string, exchange: string, instrument_type: string, website: string}} holding
 */
export const createHolding = (accountId, holding) =>
  request(`/users/me/accounts/${accountId}/holdings`, {
    method: 'POST',
    body: JSON.stringify(holding),
  });

/**
 * @param {number} accountId
 */
export const listPies = (accountId) => request(`/users/me/accounts/${accountId}/pies`);

/**
 * @param {number} accountId
 * @param {number} pieId
 */
export const listPieHoldings = (accountId, pieId) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/holdings`);

/**
 * @param {number} accountId
 * @param {number} pieId
 * @param {{symbol: string, target_pct: number}[]} allocations
 */
export const replacePieHoldings = (accountId, pieId, allocations) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/holdings`, {
    method: 'PUT',
    body: JSON.stringify({ allocations }),
  });

/**
 * Move part of an account holding into a pie.
 *
 * @param {number} accountId
 * @param {number} pieId
 * @param {{symbol: string, percent: number}} move
 */
export const importIntoPie = (accountId, pieId, move) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/import`, {
    method: 'POST',
    body: JSON.stringify(move),
  });

/**
 * Move part of a pie holding into the account.
 *
 * @param {number} accountId
 * @param {number} pieId
 * @param {{symbol: string, percent: number}} move
 */
export const exportFromPie = (accountId, pieId, move) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}/export`, {
    method: 'POST',
    body: JSON.stringify(move),
  });

/**
 * @param {number} accountId
 * @param {{name: string, description: string, icon: string | null}} pie
 */
export const createPie = (accountId, pie) =>
  request(`/users/me/accounts/${accountId}/pies`, {
    method: 'POST',
    body: JSON.stringify(pie),
  });

/**
 * Change a pie's name, description or icon. A null icon clears it, as does an empty description.
 *
 * @param {number} accountId
 * @param {number} pieId
 * @param {{name: string, description: string, icon: string | null}} pie
 */
export const updatePie = (accountId, pieId, pie) =>
  request(`/users/me/accounts/${accountId}/pies/${pieId}`, {
    method: 'PATCH',
    body: JSON.stringify(pie),
  });

/**
 * Work a previewed import out again with the symbols chosen so far; nothing is saved.
 *
 * @param {string} importId
 * @param {Record<string, string>} mappings Every symbol chosen, by the ticker as the file gives it.
 * @param {Record<string, number>} [destinations] The pie id of each symbol sent into a pie.
 */
export const remapImport = (importId, mappings, destinations = {}) =>
  request(`/users/me/imports/${importId}/remap`, {
    method: 'POST',
    body: JSON.stringify({ mappings, destinations }),
  });

/**
 * Write a previewed import: every instrument with a symbol, or only the chosen ones.
 *
 * `mappings` sets the symbol of a ticker as the file gives it, ahead of the suggestion; the
 * symbols used are remembered for the next import.
 *
 * @param {string} importId
 * @param {string[] | null} tickers
 * @param {Record<string, string>} [mappings]
 * @param {Record<string, number>} [destinations] The pie id of each symbol sent into a pie
 *   instead of the account.
 * @param {string} [progressId] An id to follow the commit with `importProgress`.
 */
export const commitImport = (
  importId,
  tickers,
  mappings = {},
  destinations = {},
  progressId = undefined,
) =>
  request(`/users/me/imports/${importId}/commit`, {
    method: 'POST',
    body: JSON.stringify({ tickers, mappings, destinations, progress_id: progressId }),
  });

/**
 * One page of the user's confirmed imports.
 *
 * @param {{ sort?: string, descending?: boolean, limit?: number, offset?: number }} [page]
 */
export const listImportRuns = ({
  sort = 'created_at',
  descending = true,
  limit = 20,
  offset = 0,
} = {}) =>
  request(
    `/users/me/import-runs?sort=${sort}&descending=${descending}&limit=${limit}&offset=${offset}`,
  );

/** The holdings an import left. */
export const listImportRunHoldings = (runId) => request(`/users/me/import-runs/${runId}/holdings`);

/** The trades an import added. */
export const listImportRunTrades = (runId) => request(`/users/me/import-runs/${runId}/trades`);
