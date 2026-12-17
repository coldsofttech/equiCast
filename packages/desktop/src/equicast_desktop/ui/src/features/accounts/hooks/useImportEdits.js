import { useEffect, useMemo, useState } from 'react';
import { remapImport } from '../../../api/accounts/index.js';

const NO_EDITS = JSON.stringify({ mappings: {}, destinations: {} });

/**
 * The symbols and pies the reader chooses for the tickers of a file, and the preview worked out
 * again to match, a moment after the last change.
 *
 * @template {{ import_id: string, positions: { ticker: string }[], instruments?: object[] }} P
 * @param {P | undefined} first The preview the page opened with.
 * @param {(update: (known: Set<string>) => Set<string>) => void} setChosen Ticks of the positions.
 * @param {(message: string) => void} setError
 */
export function useImportEdits(first, setChosen, setError) {
  // What the server last worked out: the first preview, then again after each symbol change.
  const [preview, setPreview] = useState(first);
  // The edits that preview already reflects, as JSON, so a change is only sent once.
  const [applied, setApplied] = useState(NO_EDITS);
  // The symbol typed for a file ticker; a ticker left out keeps the one the preview suggested.
  const [symbols, setSymbols] = useState(/** @type {Record<string, string>} */ ({}));
  // The pie chosen for a file ticker; a ticker left out goes into the account.
  const [pieChoices, setPieChoices] = useState(/** @type {Record<string, number>} */ ({}));
  const suggested = first?.instruments ?? [];
  // Symbols the user typed that differ from the suggestion, by the ticker as the file gives it.
  /** @type {Record<string, string>} */
  const edits = {};
  for (const item of suggested) {
    const typed = (symbols[item.source_ticker] ?? '').trim().toUpperCase();
    if (typed && typed !== (item.symbol ?? '').toUpperCase()) edits[item.source_ticker] = typed;
  }
  // The pie of each symbol that goes into one, by the symbol it will be imported under.
  /** @type {Record<string, number>} */
  const where = Object.fromEntries(
    suggested.flatMap((item) => {
      const pieId = pieChoices[item.source_ticker];
      const symbol = (edits[item.source_ticker] ?? item.symbol ?? '').toUpperCase();
      return pieId && symbol ? [[symbol, pieId]] : [];
    }),
  );
  const editsKey = JSON.stringify({ mappings: edits, destinations: where });
  const updating = editsKey !== applied;
  const positions = useMemo(() => preview?.positions ?? [], [preview]);
  // Work the preview out again shortly after the last symbol change, so the positions and trades
  // follow the symbols. A position that newly appears is ticked; the others keep their state.
  useEffect(() => {
    if (editsKey === applied || !first) return undefined;
    let current = true;
    const timer = setTimeout(() => {
      const { mappings, destinations } = JSON.parse(editsKey);
      remapImport(first.import_id, mappings, destinations)
        .then((next) => {
          if (!current) return;
          const before = new Set(positions.map((item) => item.ticker));
          const after = new Set(next.positions.map((item) => item.ticker));
          setChosen((known) => {
            const kept = [...known].filter((ticker) => after.has(ticker));
            const added = [...after].filter((ticker) => !before.has(ticker));
            return new Set([...kept, ...added]);
          });
          setPreview(next);
          setApplied(editsKey);
          setError('');
        })
        .catch((err) => {
          if (current) setError(err instanceof Error ? err.message : String(err));
        });
    }, 400);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [editsKey, applied, first, positions, setChosen, setError]);

  return { preview, symbols, setSymbols, pieChoices, setPieChoices, edits, where, updating };
}
