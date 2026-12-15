import { useState } from 'react';
import { commitImport } from '../../../api/accounts/index.js';

/**
 * Save a reviewed import, with the loading screen's props while it runs.
 *
 * Render `<ImportProgress {...progressProps} />` once and call `commit(...)` from a button. It
 * resolves when the import is saved and throws what the API said if it was not.
 *
 * @param {number | string | undefined} entries How many entries the file had, shown on the screen.
 * @param {string} [fileName]
 * @returns {{
 *   commit: (importId: string, tickers: string[] | null, mappings: Record<string, string>,
 *     destinations: Record<string, number>) => Promise<unknown>,
 *   progressProps: { run: null | object, onClose: () => void },
 * }}
 */
export function useCommitImport(entries, fileName = 'Saving your import') {
  const [run, setRun] = useState(/** @type {null | object} */ (null));

  /**
   * @param {string} importId
   * @param {string[] | null} tickers
   * @param {Record<string, string>} mappings
   * @param {Record<string, number>} destinations
   */
  async function commit(importId, tickers, mappings, destinations) {
    const id = crypto.randomUUID();
    setRun({ id, fileName, entries: Number(entries) || 0, saving: true });
    try {
      return await commitImport(importId, tickers, mappings, destinations, id);
    } finally {
      setRun(null);
    }
  }

  return { commit, progressProps: { run, onClose: () => {} } };
}
