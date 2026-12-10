import { useNavigate } from 'react-router-dom';
import { StarIcon } from '../../../icons/glyphs/StarIcon.jsx';
import { useKeyDown } from '../../../hooks/useKeyDown.js';
import config from '../../../config/config.json';
import { shortcut } from '../../../utils/shortcuts.js';

const { routes } = config.dock;
const keys = shortcut('watchlists');

/** Star icon: opens the watchlists, or Ctrl+Shift+W anywhere. */
export function WatchlistsTool() {
  const navigate = useNavigate();

  useKeyDown(keys.matches, (event) => {
    // Browsers use this to close the window, so keep it from them.
    event.preventDefault();
    navigate(routes.watchlists);
  });

  return (
    <button
      type="button"
      className="dock-button"
      aria-label="Watchlists"
      aria-keyshortcuts={keys.aria}
      title={`Watchlists (${keys.label})`}
      onClick={() => navigate(routes.watchlists)}
    >
      <StarIcon />
    </button>
  );
}
