import './PinnedWatchlist.css';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import config from '../../../../config/config.json';
import { useWatchlists } from '../../../../hooks/useWatchlists.js';
import { EmptyState } from '../../../../shared/components/EmptyState/EmptyState.jsx';
import { PageLoading } from '../../../../shared/components/PageLoading/PageLoading.jsx';
import { PinnedRows } from '../PinnedRows/PinnedRows.jsx';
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
    if (!lists) return <PageLoading label="Loading watchlists…" />;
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
      <>
        {pinned.length > 1 && (
          <div className="pinned-switch" role="group" aria-label="Pinned watchlist">
            {pinned.map((item) => (
              <button
                key={item.id}
                type="button"
                className="chip"
                aria-pressed={item.id === list.id}
                onClick={() => setChosen(item.id)}
              >
                {item.name}
              </button>
            ))}
          </div>
        )}
        <PinnedRows key={list.id} list={list} refreshMinutes={refreshMinutes} />
      </>
    );
  };

  return (
    <section className="bento-wide" aria-labelledby="pinned-watchlist-title">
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
