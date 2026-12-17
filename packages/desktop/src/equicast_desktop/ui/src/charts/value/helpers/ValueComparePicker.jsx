import { useRef, useState } from 'react';
import { BsSearch } from 'react-icons/bs';
import { searchMarket } from '../../../api/instruments/index.js';
import { useBenchmark } from '../../../hooks/useBenchmark.js';
import { Icon } from '../../../icons/Icon.jsx';
import { ProBadge } from '../../../shared/components/ProBadge/ProBadge.jsx';
import { indexSymbol, toIndexItems } from './indexItems.js';

/**
 * A search box that picks what to compare against: type part of a name and press Enter to list
 * the matches, each with its icon and name. Market indexes are listed too, and need Pro.
 * @param {object} props
 * @param {{ id: string, label: string, group: string, icon?: string | null }[]} props.items What can be compared.
 * @param {string} props.noun What is compared, such as `pie`.
 * @param {(item: { id: string, label: string }) => void} props.onPick Called with the chosen item.
 */
export function ValueComparePicker({ items, noun, onPick }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(
    /** @type {{ id: string, label: string, group: string, icon?: string | null }[] | null} */ (
      null
    ),
  );

  const [searching, setSearching] = useState(false);
  const [error, setError] = useState('');
  const benchmark = useBenchmark();
  const latest = useRef(0);

  /** @param {import('react').FormEvent} event */
  async function search(event) {
    event.preventDefault();
    const text = query.trim();
    if (!text) return;
    const turn = ++latest.current;
    const own = items.filter((item) => item.label.toLowerCase().includes(text.toLowerCase()));
    setResults(own);
    setError('');
    setSearching(true);
    try {
      const indexes = toIndexItems(await searchMarket(text));
      if (turn === latest.current) setResults([...own, ...indexes]);
    } catch (err) {
      if (turn === latest.current) setError(err instanceof Error ? err.message : String(err));
    } finally {
      if (turn === latest.current) setSearching(false);
    }
  }

  return (
    <form className="chart-compare" onSubmit={search}>
      <label className="chart-compare-field">
        <BsSearch aria-hidden="true" />
        <span className="visually-hidden">Compare against another {noun} or an index</span>
        <input
          type="search"
          placeholder={`Compare against another ${noun} or an index…`}
          autoComplete="off"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      </label>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {results && (
        <ul className="chart-compare-menu" aria-label="Comparison results">
          {results.length === 0 && !searching && (
            <li className="muted">No matching {noun}s or indexes found.</li>
          )}
          {results.map((item) => {
            const pro = indexSymbol(item.id) !== null;
            return (
              <li key={item.id}>
                <button
                  type="button"
                  disabled={pro && !benchmark}
                  onClick={() => {
                    latest.current += 1;
                    onPick(item);
                    setResults(null);
                    setQuery('');
                  }}
                >
                  <span className="chart-compare-item">
                    <Icon name={item.icon ?? undefined} size={18} />
                    {item.label}
                  </span>
                  <span className="muted">
                    {item.group} {pro && <ProBadge locked={!benchmark} />}
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </form>
  );
}
