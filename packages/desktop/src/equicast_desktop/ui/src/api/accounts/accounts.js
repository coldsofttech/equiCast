// Calls to a user's accounts and the holdings and pies inside them.
import { request } from '../core/api.js';

export const listAccounts = () => request(`/users/me/accounts`);

/**
 * @param {{name: string, description: string, account_type: string, vendor: string, icon: string | null}} account
 */
export const createAccount = (account) =>
  request(`/users/me/accounts`, {
    method: 'POST',
    body: JSON.stringify(account),
  });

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
 * Read a file and list the positions it would write; nothing is saved until it is committed.
 *
 * @param {number} accountId
 * @param {{source: string, content: string}} file
 */
export const previewImport = (accountId, file) =>
  request(`/users/me/accounts/${accountId}/imports`, {
    method: 'POST',
    body: JSON.stringify(file),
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
 */
export const commitImport = (importId, tickers, mappings = {}, destinations = {}) =>
  request(`/users/me/imports/${importId}/commit`, {
    method: 'POST',
    body: JSON.stringify({ tickers, mappings, destinations }),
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
