import { useMemo, useState } from 'react';
import { accountsOf } from '../components/OwnedShares/ownedShares.js';
import { useOwnedShares } from '../components/OwnedShares/useOwnedShares.js';

/**
 * The accounts a symbol belongs to and the one shown. An account can hold it with no shares (new, or
 * fully sold): it can still be picked for its transactions, but there are no figures to show.
 * @param {string} symbol
 */
export function useHoldingAccounts(symbol) {
  const { rows, reload } = useOwnedShares(symbol);
  const [picked, pick] = useState(/** @type {number | null} */ (null));
  const ownedRows = useMemo(() => rows.filter((row) => row.quantity > 0), [rows]);
  const accounts = useMemo(() => {
    const withShares = new Set(ownedRows.map((row) => row.accountId));
    // An empty holding must not blank the figures of the others in its account.
    return accountsOf(rows.filter((row) => row.quantity > 0 || !withShares.has(row.accountId)));
  }, [rows, ownedRows]);
  const account =
    accounts.find((item) => item.id === picked) ??
    accounts.find((item) => item.quantity > 0) ??
    accounts[0];
  const owned = account && account.quantity > 0 ? account : undefined;
  return { rows, ownedRows, accounts, account, owned, pick, reload };
}
