import './Watchlists.css';
import { useRef, useState } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import {
  addWatchlistItem,
  createWatchlist,
  deleteWatchlist,
  setDefaultWatchlist,
  setWatchlistPinned,
  updateWatchlist,
} from '../../../../api/watchlists/index.js';
import config from '../../../../config/config.js';
import { HoldingSearch } from '../../../../shared/components/HoldingSearch/HoldingSearch.jsx';
import { Spotlight } from '../../../../shared/components/Spotlight/Spotlight.jsx';
import { PageLoading } from '../../../../shared/components/PageLoading/PageLoading.jsx';
import { BuiltInPanel } from '../../components/BuiltInPanel/BuiltInPanel.jsx';
import { CompactBar } from '../../../../shared/components/CompactBar/CompactBar.jsx';
import { Icon } from '../../../../icons/Icon.jsx';
import { ListActions } from '../../components/ListActions/ListActions.jsx';
import { WatchlistForm } from '../../components/WatchlistForm/WatchlistForm.jsx';
import { WatchlistRail } from '../../components/WatchlistRail/WatchlistRail.jsx';
import { WatchlistPanel } from '../../components/WatchlistTable/WatchlistPanel.jsx';
import { useBuiltIns } from '../../hooks/useBuiltIns.js';
import { useWatchlists } from '../../../../hooks/useWatchlists.js';
import { BUILT_INS } from '../../utils/builtIns.js';

const { routes } = config.dock;

/** The user's watchlists: a rail of lists beside the symbols of the open one. */
export function Watchlists() {
  const { watchlistId, builtInKey } = useParams();
  const { builtIns, setCount } = useBuiltIns();
  const headingRef = useRef(null);
  const navigate = useNavigate();
  const { lists, error, reload } = useWatchlists();
  const { state } = useLocation();
  const [form, setForm] = useState(
    /** @type {'new' | 'rename' | null} */ (state?.create ? 'new' : null),
  );
  const [failure, setFailure] = useState('');
  const [adding, setAdding] = useState(Boolean(state?.add));
  // Counts additions, so the open list is read again after each one.
  const [added, setAdded] = useState(0);
  // The list in the address, else the default one.
  const list = builtInKey
    ? undefined
    : (lists?.find((item) => String(item.id) === watchlistId) ??
      lists?.find((item) => item.is_default));

  const builtIn = builtIns.find(({ key }) => key === builtInKey);
  const openName = builtInKey ? BUILT_INS.get(builtInKey)?.name : list?.name;
  const openCount = builtInKey ? builtIn?.item_count : list?.item_count;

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
      {openName && (
        <CompactBar
          headingRef={headingRef}
          name={openName}
          icon={list?.icon && <Icon name={list.icon} size={28} />}
        >
          {openCount != null && (
            <span className="muted">
              {openCount} {openCount === 1 ? 'instrument' : 'instruments'}
            </span>
          )}
        </CompactBar>
      )}
      <div ref={headingRef}>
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
        !error && <PageLoading label="Loading your watchlists…" />
      ) : (
        <div className="watchlists-layout">
          <WatchlistRail
            lists={lists}
            selected={list?.id}
            builtIns={builtIns}
            selectedBuiltIn={builtInKey}
          />
          {builtInKey && (
            <div className="watchlists-main">
              <BuiltInPanel
                key={builtInKey}
                builtIn={builtInKey}
                entry={builtIn}
                onCount={setCount}
              />
            </div>
          )}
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
