import './WatchlistRail.css';
import { useState } from 'react';
import { BsPinAngleFill, BsStarFill } from 'react-icons/bs';
import { Link } from 'react-router-dom';
import { reorderWatchlists } from '../../../../api/watchlists/index.js';
import config from '../../../../config/config.json';
import { Icon } from '../../../../icons/Icon.jsx';
import { useDragOrder } from '../../hooks/useDragOrder.js';
import { DragHandle } from '../DragHandle/DragHandle.jsx';

const { routes } = config.dock;

/**
 * The user's watchlists down the side, which can be rearranged.
 * @param {object} props
 * @param {import('../../hooks/useWatchlists.js').Watchlist[]} props.lists
 * @param {number | undefined} props.selected
 */
export function WatchlistRail({ lists, selected }) {
  const [error, setError] = useState('');
  const order = useDragOrder(
    lists,
    (list) => list.id,
    reorderWatchlists,
    setError,
    (list) => list.name,
  );
  return (
    <nav className="watchlist-rail" aria-label="Your watchlists">
      <ul>
        {order.ordered.map((list) => (
          <li key={list.id} {...order.rowProps(list.id)}>
            {lists.length > 1 && <DragHandle name={list.name} {...order.handleProps(list.id)} />}
            <Link
              draggable={false}
              to={`${routes.watchlists}/${list.id}`}
              aria-current={list.id === selected ? 'page' : undefined}
            >
              {list.icon && <Icon name={list.icon} />}
              <span className="watchlist-rail-name">{list.name}</span>
              {list.pinned && (
                <BsPinAngleFill
                  className="watchlist-rail-mark"
                  role="img"
                  aria-label="Pinned"
                  title="Pinned"
                />
              )}
              {list.is_default && (
                <BsStarFill
                  className="watchlist-rail-mark"
                  role="img"
                  aria-label="Default"
                  title="Default"
                />
              )}
              <span className="muted">{list.item_count}</span>
            </Link>
          </li>
        ))}
      </ul>
      <p className="visually-hidden" role="status">
        {order.announcement}
      </p>
      {error && <p role="alert">{error}</p>}
    </nav>
  );
}
