import './PinnedWatchlist.css';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import config from '../../../../config/config.js';
import { useWatchlists } from '../../../../hooks/useWatchlists.js';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { PinnedRows } from '../PinnedRows/PinnedRows.jsx';
import { PinnedWatchlistSkeleton } from '../PinnedWatchlistSkeleton/PinnedWatchlistSkeleton.jsx';
import { SectionHeading } from '../SectionHeading/SectionHeading.jsx';

const { dashboardListKey } = config.watchlists;
const { watchlists: watchlistsRoute } = config.dock.routes;

/**
 * The Dashboard card of the pinned watchlists, one at a time. The list last chosen is remembered.
 *
 * @param {{ refreshMinutes?: number }} props
 */
export function PinnedWatchlist({ refreshMinutes }) {
  const navigate = useNavigate();
  const { lists, error } = useWatchlists();
  const [chosen, setChosen] = useState(() => Number(localStorage.getItem(dashboardListKey)));
  const pinned = lists?.filter((list) => list.pinned) ?? [];
  const list = pinned.find((item) => item.id === chosen) ?? pinned[0];

  useEffect(() => {
    if (chosen) localStorage.setItem(dashboardListKey, String(chosen));
  }, [chosen]);

  const create = () => navigate(watchlistsRoute, { state: { create: true } });

  const body = () => {
    if (error) {
      return (
        <p className="login-error" role="alert">
          {error}
        </p>
      );
    }
    if (!lists) return <PinnedWatchlistSkeleton />;
    if (!list) {
      const none = lists.length === 0;
      return (
        <EmptyState
          title={none ? 'No watchlists yet' : 'No pinned watchlist'}
          description={
            none
              ? 'Create a watchlist and pin it to follow it from here.'
              : 'Pin one of your watchlists to follow it from here.'
          }
          action={none ? 'Create a watchlist' : 'Choose a watchlist'}
          onAction={none ? create : () => navigate(watchlistsRoute)}
        />
      );
    }
    return (
      <div className="pinned-card">
        <div className="pinned-switch" role="tablist" aria-label="Pinned watchlists">
          {pinned.map((item) => (
            <button
              key={item.id}
              type="button"
              role="tab"
              id={`pinned-tab-${item.id}`}
              aria-selected={item.id === list.id}
              aria-controls="pinned-panel"
              className="pinned-tab"
              onClick={() => setChosen(item.id)}
            >
              {item.name}
            </button>
          ))}
        </div>
        <div
          id="pinned-panel"
          role="tabpanel"
          aria-labelledby={`pinned-tab-${list.id}`}
          className="pinned-panel"
        >
          <PinnedRows key={list.id} list={list} refreshMinutes={refreshMinutes} />
        </div>
      </div>
    );
  };

  return (
    <section className="bento-wide bento-watchlist" aria-labelledby="pinned-watchlist-title">
      <SectionHeading
        id="pinned-watchlist-title"
        title="Watchlist"
        to={list ? `${watchlistsRoute}/${list.id}` : watchlistsRoute}
        seeAll={lists?.length ? { to: watchlistsRoute, label: 'See all watchlists' } : undefined}
        addLabel="New watchlist"
        onAdd={create}
      />
      {body()}
    </section>
  );
}
