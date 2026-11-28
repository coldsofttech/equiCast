import { useState } from 'react';
import { BsSearch } from 'react-icons/bs';
import { searchMarket } from '../api.js';
import { InstrumentLabel } from './InstrumentLabel.jsx';

/**
 * The drawer body for finding a ticker to hold directly in an account. Clicking a result calls
 * `onSelect` with it; a rejection is shown here so the drawer can stay open.
 */
export function HoldingSearch({ onSelect }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function search(event) {
    event.preventDefault();
    const text = query.trim();
    if (!text) return;
    setError('');
    setBusy(true);
    try {
      setResults(await searchMarket(text));
    } catch (err) {
      setResults(null);
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function choose(item) {
    setError('');
    setBusy(true);
    try {
      await onSelect(item);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form className="drawer-form" onSubmit={search}>
      <p>Search for a ticker to add it directly to this account, outside of any pie.</p>
      <label className="holding-search">
        <span className="visually-hidden">Search ticker or name</span>
        <BsSearch aria-hidden="true" />
        <input
          type="search"
          placeholder="Search ticker or name, then press Enter…"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      </label>
      {busy && (
        <p className="muted" role="status">
          Working…
        </p>
      )}
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {!busy && results && results.length === 0 && <p className="muted">No matches found.</p>}
      {results && results.length > 0 && (
        <ul className="holding-list" aria-label="Search results">
          {results.map((item) => (
            <li key={`${item.symbol}-${item.exchange}`}>
              <button
                type="button"
                className="holding-item holding-choice"
                disabled={busy}
                onClick={() => choose(item)}
              >
                <InstrumentLabel instrument={item} />
              </button>
            </li>
          ))}
        </ul>
      )}
    </form>
  );
}
