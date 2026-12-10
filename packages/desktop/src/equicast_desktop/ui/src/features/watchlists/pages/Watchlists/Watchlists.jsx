import './Watchlists.css';
import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  addWatchlistItem,
  createWatchlist,
  deleteWatchlist,
  setDefaultWatchlist,
  setWatchlistPinned,
  updateWatchlist,
} from '../../../../api/watchlists/index.js';
import config from '../../../../config/config.json';
import { HoldingSearch } from '../../../../shared/components/HoldingSearch/HoldingSearch.jsx';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { ListActions } from '../../components/ListActions/ListActions.jsx';
import { WatchlistForm } from '../../components/WatchlistForm/WatchlistForm.jsx';
import { WatchlistRail } from '../../components/WatchlistRail/WatchlistRail.jsx';
import { WatchlistPanel } from '../../components/WatchlistTable/WatchlistPanel.jsx';
import { useWatchlists } from '../../hooks/useWatchlists.js';

const { routes } = config.dock;

/** The user's watchlists: a rail of lists beside the symbols of the open one. */
export function Watchlists() {
  const { watchlistId } = useParams();
  const navigate = useNavigate();
  const { lists, error, reload } = useWatchlists();
  const [form, setForm] = useState(/** @type {'new' | 'rename' | null} */ (null));
  const [failure, setFailure] = useState('');
  const [adding, setAdding] = useState(false);
  // Counts additions, so the open list is read again after each one.
  const [added, setAdded] = useState(0);
  // The list in the address, else the default one.
  const list =
    lists?.find((item) => String(item.id) === watchlistId) ??
    lists?.find((item) => item.is_default);

  /** @param {Promise<unknown>} change */
  const apply = (change) =>
    change
      .then(() => {
        setFailure('');
        reload();
      })
      .catch((err) => setFailure(err instanceof Error ? err.message : String(err)));

  /** @param {{ name: string, description: string, icon: string | null }} details */
  const save = async (details) => {
    if (form === 'rename' && list) {
      await updateWatchlist(list.id, details);
    } else {
      const created = await createWatchlist(details);
      navigate(`${routes.watchlists}/${created.id}`);
    }
    setForm(null);
    reload();
  };

  /** @param {{ symbol: string }} item */
  const add = async ({ symbol }) => {
    if (!list) return;
    const skipped = await addWatchlistItem(list.id, symbol);
    // The reply has an entry for each list, empty when nothing was skipped.
    if (skipped.some((entry) => entry.symbols.length > 0))
      throw new Error(`${symbol} is already in ${list.name}.`);
    setAdding(false);
    setAdded((count) => count + 1);
    reload();
  };

  return (
    <section className="watchlists" aria-labelledby="watchlists-title">
      <div className="watchlists-titlebar">
        <h2 id="watchlists-title" className="eyebrow">
          Watchlists
        </h2>
        <div className="page-heading">
          <h1 className="page-title">Your watchlists</h1>
          <button type="button" className="button-primary" onClick={() => setForm('new')}>
            Create watchlist
          </button>
        </div>
      </div>
      <p className="muted">Follow instruments without holding them.</p>
      {(error || failure) && <p role="alert">{error || failure}</p>}
      {!lists ? (
        !error && <p className="muted">Loading…</p>
      ) : (
        <div className="watchlists-layout">
          <WatchlistRail lists={lists} selected={list?.id} />
          {list && (
            <div className="watchlists-main">
              <WatchlistPanel
                key={`${list.id}-${added}`}
                list={list}
                onChanged={reload}
                heading={
                  <div>
                    <h3>{list.name}</h3>
                    {list.description && <p className="muted">{list.description}</p>}
                  </div>
                }
                actions={
                  <ListActions
                    key={list.id}
                    list={list}
                    onAdd={() => setAdding(true)}
                    onRename={() => setForm('rename')}
                    onDefault={() => apply(setDefaultWatchlist(list.id))}
                    onPin={(pinned) => apply(setWatchlistPinned(list.id, pinned))}
                    onDelete={() =>
                      apply(deleteWatchlist(list.id).then(() => navigate(routes.watchlists)))
                    }
                  />
                }
              />
            </div>
          )}
        </div>
      )}
      <Spotlight open={adding} label="Add instrument" onClose={() => setAdding(false)}>
        <HoldingSearch onSelect={add} />
      </Spotlight>
      <Spotlight
        open={form !== null}
        label={form === 'rename' ? 'Edit watchlist' : 'Create watchlist'}
        onClose={() => setForm(null)}
      >
        <div className="spotlight-confirm">
          <h2>{form === 'rename' ? 'Edit watchlist' : 'Create watchlist'}</h2>
          <WatchlistForm
            initial={form === 'rename' ? list : undefined}
            submitLabel={form === 'rename' ? 'Save changes' : 'Create watchlist'}
            onSubmit={save}
          />
        </div>
      </Spotlight>
    </section>
  );
}
