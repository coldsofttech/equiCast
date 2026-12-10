import { useLocation, useNavigate } from 'react-router-dom';
import { FunnelIcon } from '../../../icons/glyphs/glyphs.jsx';
import { useKeyDown } from '../../../hooks/useKeyDown.js';
import config from '../../../config/config.json';
import { shortcut } from '../../../utils/shortcuts.js';

const { routes } = config.dock;
const screenerKeys = shortcut('screener');

/** Funnel icon: opens the screener page, or Ctrl+Shift+K anywhere. */
export function ScreenerTool() {
  const navigate = useNavigate();
  const { pathname } = useLocation();

  useKeyDown(screenerKeys.matches, (event) => {
    event.preventDefault();
    // Already on the Screener: go to its ticker box instead.
    if (pathname === routes.screener) document.getElementById('screener-text')?.focus();
    else navigate(routes.screener);
  });

  return (
    <button
      type="button"
      className="dock-button"
      aria-label="Screener"
      aria-keyshortcuts={screenerKeys.aria}
      title={`Screener (${screenerKeys.label})`}
      onClick={() => navigate(routes.screener)}
    >
      <FunnelIcon />
    </button>
  );
}
