import { useEffect, useState } from 'react';
import { listAccounts } from '../../../../api/accounts/index.js';

/**
 * Narrows a list to one account's holdings. Left out while there is only one to choose.
 * @param {{ value: string, onChange: (accountId: string) => void }} props
 */
export function AccountSelect({ value, onChange }) {
  const [accounts, setAccounts] = useState(/** @type {{ id: number, name: string }[]} */ ([]));

  useEffect(() => {
    let current = true;
    listAccounts()
      .then((found) => {
        if (current && found) setAccounts(found);
      })
      // Without them the list still covers every account.
      .catch(() => {});
    return () => {
      current = false;
    };
  }, []);

  if (accounts.length < 2) return null;
  return (
    <select
      className="watchlist-account"
      aria-label="Account"
      value={value}
      onChange={(event) => onChange(event.target.value)}
    >
      <option value="">All accounts</option>
      {accounts.map((account) => (
        <option key={account.id} value={account.id}>
          {account.name}
        </option>
      ))}
    </select>
  );
}
