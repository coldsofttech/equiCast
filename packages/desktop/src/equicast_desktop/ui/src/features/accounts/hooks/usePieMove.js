import { useCallback, useMemo, useRef, useState } from 'react';
import { listHoldingQuantities } from '../../../api/accounts/index.js';

/** @typedef {{ symbol: string, quantity: number }} MoveOption */

/**
 * State of the Import and Export dialog of a pie. The dialog opens at once; for an import the
 * account's quantities load while it is open.
 *
 * @param {number} accountId
 * @param {{ symbol: string, quantity: number }[]} holdings The pie's holdings, for an export.
 * @returns {{ mode: 'import' | 'export' | null, options: MoveOption[], loading: boolean,
 *   error: string, open: (mode: 'import' | 'export') => void, close: () => void }}
 */
export function usePieMove(accountId, holdings) {
  const [mode, setMode] = useState(/** @type {'import' | 'export' | null} */ (null));
  const [imported, setImported] = useState(/** @type {MoveOption[] | null} */ (null));
  const [error, setError] = useState('');
  const ticket = useRef(0);

  const open = useCallback(
    /** @param {'import' | 'export'} next */
    (next) => {
      const mine = ++ticket.current;
      setError('');
      setImported(null);
      setMode(next);
      if (next !== 'import') return;
      listHoldingQuantities(accountId)
        .then((items) => {
          if (ticket.current !== mine) return;
          setImported(items.map((item) => ({ symbol: item.ticker, quantity: item.quantity })));
        })
        .catch((err) => {
          if (ticket.current === mine) setError(err instanceof Error ? err.message : String(err));
        });
    },
    [accountId],
  );

  const close = useCallback(() => {
    ticket.current += 1;
    setMode(null);
  }, []);

  const exported = useMemo(
    () => holdings.map((item) => ({ symbol: item.symbol, quantity: item.quantity })),
    [holdings],
  );
  const source = mode === 'import' ? imported : exported;
  const options = useMemo(() => (source ?? []).filter((item) => item.quantity > 0), [source]);
  const loading = mode === 'import' && imported === null && !error;
  return { mode, options, loading, error, open, close };
}
