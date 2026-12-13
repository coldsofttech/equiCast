import { useState } from 'react';
import { BsSearch } from 'react-icons/bs';
import { searchMarket } from '../../../api/instruments/index.js';
import { useBenchmark } from '../../../hooks/useBenchmark.js';
import { InstrumentLabel } from '../../../shared/components/InstrumentLabel/InstrumentLabel.jsx';
import { ProBadge } from '../../../shared/components/ProBadge/ProBadge.jsx';
import { comparable, needsBenchmark } from './compareTypes.js';

/**
 * A search box that picks a second instrument to compare against.
 * @param {object} props
 * @param {string | null | undefined} props.instrumentType Type of the instrument being compared.
 * @param {(item: any) => void} props.onPick Called with the chosen instrument.
 */
export function CompareSearch({ instrumentType, onPick }) {
  const [query, setQuery] = useState('');
  /** @type {[any[] | null, (results: any[] | null) => void]} */
  const [results, setResults] = useState(/** @type {any[] | null} */ (null));
  const [error, setError] = useState('');
  const benchmark = useBenchmark();

  /** @param {import('react').FormEvent} event */
  async function search(event) {
    event.preventDefault();
    const text = query.trim();
    if (!text) return;
    setError('');
    try {
      setResults(comparable(instrumentType, await searchMarket(text)));
    } catch (err) {
      setResults(null);
      setError(err instanceof Error ? err.message : String(err));
    }
  }

  /**
   * Moves focus through the input and the result buttons with the arrow keys.
   * @param {import('react').KeyboardEvent<HTMLFormElement>} event
   */
  function navigate(event) {
    if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return;
    const input = event.currentTarget.querySelector('input');
    /** @type {HTMLElement[]} */
    const stops = [
      ...(input ? [input] : []),
      ...event.currentTarget.querySelectorAll('.chart-compare-menu button:not(:disabled)'),
    ].filter((stop) => stop instanceof HTMLElement);
    const index = stops.findIndex((stop) => stop === document.activeElement);
    if (index < 0) return;
    event.preventDefault();
    const step = event.key === 'ArrowDown' ? 1 : -1;
    stops[Math.min(Math.max(index + step, 0), stops.length - 1)].focus();
  }

  return (
    // The form only relays arrow keys pressed inside its own focusable controls.
    // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <form className="chart-compare" onSubmit={search} onKeyDown={navigate}>
      <label className="chart-compare-field">
        <BsSearch aria-hidden="true" />
        <span className="visually-hidden">Compare against a stock or ETF</span>
        <input
          type="search"
          placeholder="Compare against a stock, ETF…"
          autoComplete="off"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      </label>
      {error && (
        <p className="login-error chart-compare-menu" role="alert">
          {error}
        </p>
      )}
      {results && (
        <ul className="chart-compare-menu" aria-label="Comparison results">
          {results.length === 0 && <li className="muted">No matches found.</li>}
          {results.map((item) => {
            const pro = needsBenchmark(instrumentType, item.instrument_type);
            return (
              <li key={`${item.symbol}-${item.exchange}`}>
                <button
                  type="button"
                  disabled={pro && !benchmark}
                  onClick={() => {
                    onPick(item);
                    setResults(null);
                    setQuery('');
                  }}
                >
                  <InstrumentLabel instrument={item} />
                  {pro && <ProBadge locked={!benchmark} />}
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </form>
  );
}
