import { useState } from 'react';
import { BsPlusLg, BsSearch } from 'react-icons/bs';
import {
  addWatchlistItem,
  createWatchlist,
  removeWatchlistItems,
} from '../../../api/watchlists/index.js';
import config from '../../../config/config.json';
import { WatchOption } from './WatchOption.jsx';
import { refreshWatched } from './watchStore.js';

/**
 * The lists an instrument can be in, ticked where it is. One box finds a list, or names a new one.
 * @param {object} props
 * @param {string} props.symbol
 * @param {number[]} props.held The ids of the lists holding it.
 * @param {import('./watchStore.js').List[]} props.lists
 * @param {string} [props.failure] Why adding it to the default list failed.
 */
export function WatchPicker({ symbol, held, lists, failure = '' }) {
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(failure);
  const wanted = text.trim();
  const lower = wanted.toLowerCase();
  const found = lists.filter((list) => list.name.toLowerCase().includes(lower));
  const isNew = wanted !== '' && !lists.some((list) => list.name.toLowerCase() === lower);

  /** @param {() => Promise<unknown>} change */
  async function apply(change) {
    setBusy(true);
    setError('');
    try {
      await change();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
    // Read again even after a failure: part of the change may have been made.
    await refreshWatched().catch(() => {});
    setBusy(false);
  }

  /** @param {import('react').FormEvent} event */
  function create(event) {
    event.preventDefault();
    if (!isNew || busy) return;
    apply(async () => {
      const list = await createWatchlist({ name: wanted });
      setText('');
      await addWatchlistItem(list.id, symbol);
    });
  }

  return (
    <form className="watch-picker" onSubmit={create}>
      <label className="watch-picker-find">
        <BsSearch aria-hidden="true" />
        <input
          type="text"
          data-autofocus
          aria-label="Find or create a watchlist"
          placeholder="Find or create a list"
          autoComplete="off"
          maxLength={config.watchlists.nameMaxLength}
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
      </label>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <ul aria-label="Watchlists">
        {found.map((list) => (
          <WatchOption
            key={list.id}
            list={list}
            checked={held.includes(list.id)}
            disabled={busy}
            onChange={(add) =>
              apply(() =>
                add ? addWatchlistItem(list.id, symbol) : removeWatchlistItems(list.id, [symbol]),
              )
            }
          />
        ))}
      </ul>
      {isNew && (
        <button type="submit" className="watch-picker-create" disabled={busy}>
          <BsPlusLg aria-hidden="true" />
          <span>Create “{wanted}”</span>
        </button>
      )}
    </form>
  );
}
