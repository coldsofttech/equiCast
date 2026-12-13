import './WatchlistRail.css';
import { useState } from 'react';
import { BsChevronDown, BsPinAngleFill, BsStarFill } from 'react-icons/bs';
import { Link } from 'react-router-dom';
import { reorderWatchlists } from '../../../../api/watchlists/index.js';
import config from '../../../../config/config.json';
import { Icon } from '../../../../icons/Icon.jsx';
import { useDragOrder } from '../../../../hooks/useDragOrder.js';
import { BUILT_INS } from '../../utils/builtIns.js';
import { DragHandle } from '../../../../shared/components/DragHandle/DragHandle.jsx';
import { ProBadge } from '../../../../shared/components/ProBadge/ProBadge.jsx';

const { routes } = config.dock;

/**
 * The built-in lists, then the user's own, which can be rearranged.
 * @param {object} props
 * @param {import('../../../../hooks/useWatchlists.js').Watchlist[]} props.lists
 * @param {number | undefined} props.selected
 * @param {{ key: string, item_count: number | null, pro_locked?: boolean }[]} [props.builtIns]
 * @param {string} [props.selectedBuiltIn]
 */
export function WatchlistRail({ lists, selected, builtIns = [], selectedBuiltIn }) {
  const [error, setError] = useState('');
  // Closed, unless the page opens on one of them.
  const [open, setOpen] = useState(Boolean(selectedBuiltIn));
  const order = useDragOrder(
    lists,
    (list) => list.id,
    reorderWatchlists,
    setError,
    (list) => list.name,
  );
  return (
    <nav className="watchlist-rail" aria-label="Your watchlists">
      {builtIns.length > 0 && (
        <>
          <details
            className="watchlist-rail-builtin"
            open={open}
            onToggle={(event) => setOpen(event.currentTarget.open)}
          >
            <summary>
              <span className="eyebrow">Built-in</span>
              <BsChevronDown aria-hidden="true" />
            </summary>
            <ul>
              {builtIns.map(({ key, item_count, pro_locked }) => (
                <li key={key}>
                  <Link
                    to={`${routes.watchlists}/built-in/${key}`}
                    aria-current={key === selectedBuiltIn ? 'page' : undefined}
                  >
                    <span className="watchlist-rail-name">{BUILT_INS.get(key)?.name ?? key}</span>
                    {BUILT_INS.get(key)?.pro && <ProBadge locked={pro_locked} compact />}
                    <span className="muted">{item_count}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </details>
          <p className="eyebrow">Your lists</p>
        </>
      )}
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
