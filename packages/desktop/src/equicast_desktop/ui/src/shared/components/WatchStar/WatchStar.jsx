import './WatchStar.css';
import {
  useCallback,
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  useSyncExternalStore,
} from 'react';
import { createPortal } from 'react-dom';
import { BsStar, BsStarFill } from 'react-icons/bs';
import { addToDefaultWatchlist } from '../../../api/watchlists/index.js';
import { useDismiss } from '../../../hooks/useDismiss.js';
import { useKeyDown } from '../../../hooks/useKeyDown.js';
import { shortcut } from '../../../utils/shortcuts.js';
import { useAnchored } from './useAnchored.js';
import { WatchPicker } from './WatchPicker.jsx';
import { refreshWatched, subscribeWatched, watched } from './watchStore.js';

const watchKeys = shortcut('watch');

/**
 * Follows an instrument. An empty star adds it to the default watchlist and opens the choice of
 * lists; a filled one only opens the choice.
 * @param {object} props
 * @param {string} props.symbol
 * @param {boolean} [props.page] Whether it is the instrument of the page: a labelled button,
 *   which also answers the keyboard shortcut.
 */
export function WatchStar({ symbol, page = false }) {
  const state = useSyncExternalStore(subscribeWatched, watched);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const key = symbol.toUpperCase();
  const held = (state && Reflect.get(state.memberships, key)) || [];
  const followed = held.length > 0;
  const panelId = useId();
  const buttonRef = useRef(/** @type {HTMLButtonElement | null} */ (null));
  const panelRef = useRef(/** @type {HTMLDivElement | null} */ (null));
  const shown = open && Boolean(state);
  // The panel is drawn on the body, so a press on it or on the button counts as inside.
  const inside = useMemo(
    () => ({
      current: /** @type {any} */ ({
        contains: (/** @type {Node} */ node) =>
          Boolean(panelRef.current?.contains(node) || buttonRef.current?.contains(node)),
      }),
    }),
    [],
  );
  const close = useCallback(() => {
    // Focus goes back to the button unless the user has already moved elsewhere.
    if (panelRef.current?.contains(document.activeElement)) buttonRef.current?.focus();
    setOpen(false);
  }, []);
  useDismiss(shown, inside, close);
  useAnchored(shown, buttonRef, panelRef);
  useEffect(() => {
    if (shown) panelRef.current?.querySelector('[data-autofocus]')?.focus();
  }, [shown]);
  const label = followed ? `Choose watchlists for ${symbol}` : `Add ${symbol} to watchlist`;

  async function press() {
    if (open) {
      close();
      return;
    }
    setError('');
    if (!followed) {
      setBusy(true);
      try {
        await addToDefaultWatchlist(symbol);
        await refreshWatched();
      } catch (err) {
        setError(err instanceof Error ? err.message : String(err));
      } finally {
        setBusy(false);
      }
    }
    setOpen(true);
  }

  useKeyDown(
    watchKeys.matches,
    (event) => {
      // Also stops the window's own bookmark action.
      event.preventDefault();
      // Not behind another dialog, such as the ticker search.
      if (!event.repeat && !document.querySelector('[aria-modal="true"]')) press();
    },
    page && Boolean(state) && !busy,
  );

  const star = followed ? <BsStarFill aria-hidden="true" /> : <BsStar aria-hidden="true" />;
  const kind = page ? 'watch-pill' : 'icon-button watch-star';

  return (
    <>
      <button
        ref={buttonRef}
        type="button"
        className={`${kind}${followed ? ' watch-star-on' : ''}`}
        aria-label={label}
        aria-haspopup="dialog"
        aria-expanded={shown}
        aria-controls={shown ? panelId : undefined}
        aria-keyshortcuts={page ? watchKeys.aria : undefined}
        title={page ? `${label} (${watchKeys.label})` : label}
        disabled={!state || busy}
        onClick={press}
      >
        {star}
        {page && <span>{followed ? 'Watching' : 'Watch'}</span>}
      </button>
      {shown &&
        createPortal(
          <div
            id={panelId}
            ref={panelRef}
            className="watch-panel"
            role="dialog"
            aria-label={`Watchlists for ${symbol}`}
            // Tabbing out of the panel closes it.
            onBlur={(event) => {
              const next = event.relatedTarget;
              if (next && !inside.current.contains(next)) setOpen(false);
            }}
          >
            <WatchPicker symbol={symbol} held={held} lists={state?.lists ?? []} failure={error} />
          </div>,
          document.body,
        )}
    </>
  );
}
