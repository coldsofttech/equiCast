import { useMemo, useState } from 'react';

/** Where an instrument's symbol came from, as a reader would say it. */
export const MATCH_LABELS = {
  saved: 'Saved',
  isin: 'Found by ISIN',
  ticker: 'Guessed',
  manual: 'Chosen',
  none: 'Not found',
};

const NO_SORT = { key: '', ascending: true };

/** The value each sortable column sorts by. */
const SORT_VALUES = {
  ticker: (item) => item.source_ticker,
  match: (item) => MATCH_LABELS[item.match] ?? item.match,
};

/**
 * Filters instruments by match and sorts them by file ticker or match; clicking a sorted column
 * cycles ascending, descending, then back to the order of the file.
 *
 * @param {{ source_ticker: string, match: string }[]} instruments
 * @returns {{ view: typeof instruments, match: string, setMatch: (match: string) => void,
 *   sort: { key: string, ascending: boolean }, sortBy: (key: string) => void }}
 */
export function useInstrumentView(instruments) {
  const [match, setMatch] = useState('');
  const [sort, setSort] = useState(NO_SORT);

  const sortBy = (key) =>
    setSort((current) => {
      if (current.key !== key) return { key, ascending: true };
      return current.ascending ? { key, ascending: false } : NO_SORT;
    });

  const view = useMemo(() => {
    const kept = match ? instruments.filter((item) => item.match === match) : instruments;
    const value = SORT_VALUES[sort.key];
    if (!value) return kept;
    const sign = sort.ascending ? 1 : -1;
    return [...kept].sort((a, b) => sign * value(a).localeCompare(value(b)));
  }, [instruments, match, sort]);

  return { view, match, setMatch, sort, sortBy };
}
