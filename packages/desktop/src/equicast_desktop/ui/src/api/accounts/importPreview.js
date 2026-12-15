import { request } from '../core/api.js';

/**
 * Read a file and say what importing it into an account would do. Nothing is saved.
 *
 * @param {number} accountId
 * @param {{ source: string, content: string, progress_id?: string }} file
 * @param {AbortSignal} [signal] Stops waiting for the answer.
 */
export const previewImport = (accountId, file, signal) =>
  request(`/users/me/accounts/${accountId}/imports`, {
    method: 'POST',
    body: JSON.stringify(file),
    signal,
  });

/** @param {string} progressId The `progress_id` sent with a preview that is still running. */
export const importProgress = (progressId) => request(`/users/me/import-progress/${progressId}`);
