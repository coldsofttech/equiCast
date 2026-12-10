import './HoldingSearch.css';
import { useState } from 'react';
import { BsBoxArrowUpRight, BsSearch } from 'react-icons/bs';
import { getTickerRequest, searchMarket } from '../../../api/instruments/index.js';
import { InstrumentLabel } from '../InstrumentLabel/InstrumentLabel.jsx';

/** @typedef {{ symbol: string, exchange: string, [field: string]: any }} SearchItem */

/**
 * The spotlight body for searching the market by ticker or name. With `onSelect`, clicking a result
 * calls it and a rejection is shown here so the spotlight can stay open; without it, results are
 * only listed.
 *
 * @param {object} props
 * @param {(item: SearchItem) => unknown} [props.onSelect]
 */
export function HoldingSearch({ onSelect }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(/** @type {SearchItem[] | null} */ (null));
  const [error, setError] = useState('');
  // The status text while a request is running, or empty.
  const [status, setStatus] = useState('');
  const busy = status !== '';
  const [requestUrl, setRequestUrl] = useState('');

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function search(event) {
    event.preventDefault();
    const text = query.trim();
    if (!text) return;
    setError('');
    setRequestUrl('');
    setStatus('Searching…');
    try {
      const found = await searchMarket(text);
      setResults(found);
      if (found.length === 0) {
        // Nothing matched, so offer the form for asking the community to add it.
        getTickerRequest(text)
          .then((body) => setRequestUrl(body.url))
          .catch(() => {});
      }
    } catch (err) {
      setResults(null);
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setStatus('');
    }
  }

  /** @param {SearchItem} item */
  async function choose(item) {
    setError('');
    setStatus('Working…');
    try {
      await onSelect?.(item);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setStatus('');
    }
  }

  /**
   * Moves focus through the input and the result buttons with the arrow keys.
   * @param {import('react').KeyboardEvent<HTMLFormElement>} event
   */
  function navigate(event) {
    if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return;
    const stops = /** @type {HTMLElement[]} */ ([
      ...event.currentTarget.querySelectorAll('input, button.holding-choice:not(:disabled)'),
    ]);
    const index = stops.indexOf(/** @type {HTMLElement} */ (document.activeElement));
    if (index < 0) return;
    event.preventDefault();
    const step = event.key === 'ArrowDown' ? 1 : -1;
    stops[Math.min(Math.max(index + step, 0), stops.length - 1)].focus();
  }

  return (
    // The key handler only moves focus between the form's own controls; each one stays operable on
    // its own, so the form needs no role.
    // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <form className="spotlight-form" onSubmit={search} onKeyDown={navigate}>
      <label className="holding-search">
        <span className="visually-hidden">Search ticker or name</span>
        <BsSearch aria-hidden="true" />
        <input
          type="search"
          placeholder="Search ticker or name, then press Enter…"
          autoComplete="off"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      </label>
      {busy && (
        <p className="muted" role="status">
          {status}
        </p>
      )}
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {!busy && results && results.length === 0 && (
        <p className="muted">
          No matches found.
          {requestUrl && (
            <>
              {' '}
              <a
                className="profile-link isin-panel-link"
                href={requestUrl}
                target="_blank"
                rel="noopener noreferrer"
              >
                Request this ticker on GitHub
                <BsBoxArrowUpRight aria-hidden="true" />
              </a>
            </>
          )}
        </p>
      )}
      {results && results.length > 0 && (
        <ul className="holding-list" aria-label="Search results">
          {results.map((item) => (
            <li key={`${item.symbol}-${item.exchange}`}>
              {onSelect ? (
                <button
                  type="button"
                  className="holding-item holding-choice"
                  disabled={busy}
                  onClick={() => choose(item)}
                >
                  <InstrumentLabel instrument={item} />
                </button>
              ) : (
                <div className="holding-item holding-choice holding-result">
                  <InstrumentLabel instrument={item} />
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </form>
  );
}
