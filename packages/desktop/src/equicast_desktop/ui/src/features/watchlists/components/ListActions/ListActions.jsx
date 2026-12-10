import { useState } from 'react';
import { BsPencil, BsPinAngle, BsPinAngleFill, BsPlusLg, BsStar, BsTrash } from 'react-icons/bs';

/**
 * What can be done with the open watchlist. The default one cannot be deleted; deleting any
 * other asks to be confirmed.
 * @param {object} props
 * @param {import('../../../../hooks/useWatchlists.js').Watchlist} props.list
 * @param {() => void} props.onAdd
 * @param {() => void} props.onRename
 * @param {() => void} props.onDefault
 * @param {(pinned: boolean) => void} props.onPin
 * @param {() => void} props.onDelete
 */
export function ListActions({ list, onAdd, onRename, onDefault, onPin, onDelete }) {
  const [confirming, setConfirming] = useState(false);

  if (confirming) {
    return (
      <div>
        <div className="profile-actions">
          <button type="button" className="settings-delete" onClick={onDelete}>
            Delete watchlist
          </button>
          <button type="button" className="profile-link" onClick={() => setConfirming(false)}>
            Cancel
          </button>
        </div>
      </div>
    );
  }
  return (
    <div className="watchlist-actions">
      <button
        type="button"
        className="icon-button"
        aria-label="Add instrument"
        title="Add instrument"
        onClick={onAdd}
      >
        <BsPlusLg aria-hidden="true" />
      </button>
      <button
        type="button"
        className="icon-button"
        aria-label="Edit"
        title="Edit"
        onClick={onRename}
      >
        <BsPencil aria-hidden="true" />
      </button>
      {!list.is_default && (
        <button
          type="button"
          className="icon-button"
          aria-label="Make default"
          title="Make default"
          onClick={onDefault}
        >
          <BsStar aria-hidden="true" />
        </button>
      )}
      <button
        type="button"
        className="icon-button"
        aria-label="Pin"
        title={list.pinned ? 'Unpin' : 'Pin'}
        aria-pressed={list.pinned}
        onClick={() => onPin(!list.pinned)}
      >
        {list.pinned ? <BsPinAngleFill aria-hidden="true" /> : <BsPinAngle aria-hidden="true" />}
      </button>
      {!list.is_default && (
        <button
          type="button"
          className="icon-button"
          aria-label="Delete"
          title="Delete"
          onClick={() => setConfirming(true)}
        >
          <BsTrash aria-hidden="true" />
        </button>
      )}
    </div>
  );
}
