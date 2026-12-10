import { useCallback, useEffect, useState } from 'react';
import {
  listAccounts,
  listHoldings,
  listPieHoldings,
  listPies,
} from '../../../../api/accounts/index.js';
import { accountRow, pieRow } from './ownedShares.js';

/**
 * Where a user holds a symbol: directly in an account or inside one of its pies. Holdings with no
 * shares (new, or fully sold) are included.
 * @param {string} symbol
 * @returns {{ rows: import('./ownedShares.js').OwnedRow[], reload: () => void }}
 */
export function useOwnedShares(symbol) {
  const [found, setFound] = useState(
    /** @type {{ key: string, rows: import('./ownedShares.js').OwnedRow[] } | null} */ (null),
  );
  const [version, setVersion] = useState(0);
  const key = symbol;
  const same = (/** @type {string} */ a, /** @type {string} */ b) =>
    a.toLowerCase() === b.toLowerCase();

  useEffect(() => {
    let active = true;
    const ofAccount = async (/** @type {{ id: number, name: string }} */ account) => {
      const [holdings, pies] = await Promise.all([listHoldings(account.id), listPies(account.id)]);
      const direct = holdings
        .filter((held) => same(held.ticker, symbol))
        .map((held) => accountRow(account, held));
      const inPies = await Promise.all(
        pies.map(async (pie) => {
          const held = (await listPieHoldings(account.id, pie.id)).find((item) =>
            same(item.symbol, symbol),
          );
          return held ? [pieRow(account, pie, held)] : [];
        }),
      );
      return [...direct, ...inPies.flat()];
    };
    listAccounts()
      .then((accounts) => Promise.all(accounts.map(ofAccount)))
      .then((groups) => {
        if (active) setFound({ key, rows: groups.flat() });
      })
      .catch(() => {
        if (active) setFound({ key, rows: [] });
      });
    return () => {
      active = false;
    };
  }, [symbol, key, version]);

  const reload = useCallback(() => setVersion((was) => was + 1), []);
  return { rows: found?.key === key ? found.rows : [], reload };
}
