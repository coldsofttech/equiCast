import './WatchlistRail.css';
import { BsPinAngleFill, BsStarFill } from 'react-icons/bs';
import { Link } from 'react-router-dom';
import config from '../../../../config/config.json';
import { Icon } from '../../../../icons/Icon.jsx';

const { routes } = config.dock;

/**
 * The user's watchlists down the side.
 * @param {object} props
 * @param {import('../../hooks/useWatchlists.js').Watchlist[]} props.lists
 * @param {number | undefined} props.selected
 */
export function WatchlistRail({ lists, selected }) {
  return (
    <nav className="watchlist-rail" aria-label="Your watchlists">
      <ul>
        {lists.map((list) => (
          <li key={list.id}>
            <Link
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
    </nav>
  );
}
