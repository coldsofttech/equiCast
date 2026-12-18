import { useNavigate } from 'react-router-dom';
import { useKeyDown } from '../../../hooks/useKeyDown.js';
import config from '../../../config/config.js';
import { shortcut } from '../../../utils/shortcuts.js';

const { routes } = config.dock;
const targets = [
  [shortcut('accounts'), routes.accounts],
  [shortcut('dashboard'), routes.dashboard],
  [shortcut('help'), routes.help],
  [shortcut('settings'), routes.settings],
  [shortcut('appSettings'), routes.appSettings],
];

/** @param {{ keys: ReturnType<typeof shortcut>, route: string }} props */
function GoTo({ keys, route }) {
  const navigate = useNavigate();
  useKeyDown(keys.matches, (event) => {
    event.preventDefault();
    navigate(route);
  });
  return null;
}

/**
 * Page shortcuts that work from anywhere: all accounts, dashboard, help, user settings and app
 * settings.
 */
export function NavShortcuts() {
  return targets.map(([keys, route]) => <GoTo key={keys.id} keys={keys} route={route} />);
}
