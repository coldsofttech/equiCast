import { useEffect, useState } from 'react';
import { listAccounts, listPies } from '../../../api/accounts/index.js';

/** @typedef {{ id: number, name: string, pies: { id: number, name: string }[] }} SourceAccount */

/** The accounts a goal can be funded by, each with its pies. */
export function useSourceOptions() {
  const [accounts, setAccounts] = useState(/** @type {SourceAccount[] | null} */ (null));
  const [error, setError] = useState('');

  useEffect(() => {
    let current = true;
    listAccounts()
      .then((found) =>
        Promise.all(found.map(async ({ id, name }) => ({ id, name, pies: await listPies(id) }))),
      )
      .then((withPies) => {
        if (current) setAccounts(withPies);
      })
      .catch((err) => {
        if (current) setError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      current = false;
    };
  }, []);

  return { accounts, error };
}
