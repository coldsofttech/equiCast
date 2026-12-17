import './Dock.css';
import { useCallback, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { EyeIcon, SearchIcon } from '../../../icons/glyphs/glyphs.jsx';
import { useDismiss } from '../../../hooks/useDismiss.js';
import { useKeyDown } from '../../../hooks/useKeyDown.js';
import config from '../../../config/config.js';
import { shortcut } from '../../../utils/shortcuts.js';
import { HoldingSearch } from '../HoldingSearch/HoldingSearch.jsx';
import { LogoMark } from '../Logo/Logo.jsx';
import { ThemeMenu } from '../ThemeMenu/ThemeMenu.jsx';
import { NavArrows } from '../NavArrows/NavArrows.jsx';
import { Spotlight } from '../Spotlight/Spotlight.jsx';
import { AccountsTool } from './AccountsTool.jsx';
import { ImportTool } from './ImportTool.jsx';
import { InfoTool } from './InfoTool.jsx';
import { ScreenerTool } from './ScreenerTool.jsx';
import { WatchlistsTool } from './WatchlistsTool.jsx';
import { GoalsTool } from './GoalsTool.jsx';

const { logoSize, routes } = config.dock;
const { defaultCurrency } = config.format;
const searchKeys = shortcut('search');
const accountsKeys = shortcut('accounts');
const dashboardKeys = shortcut('dashboard');
const helpKeys = shortcut('help');

/** Ctrl+Shift+A opens all accounts, Ctrl+Shift+H the dashboard and F1 the help, from anywhere. */
function NavShortcuts() {
  const navigate = useNavigate();

  useKeyDown(accountsKeys.matches, (event) => {
    event.preventDefault();
    navigate(routes.accounts);
  });
  useKeyDown(dashboardKeys.matches, (event) => {
    event.preventDefault();
    navigate(routes.dashboard);
  });
  useKeyDown(helpKeys.matches, (event) => {
    event.preventDefault();
    navigate(routes.help);
  });

  return null;
}

function SearchTool() {
  const [open, setOpen] = useState(false);
  const close = useCallback(() => setOpen(false), []);
  const navigate = useNavigate();

  useKeyDown(searchKeys.matches, (event) => {
    event.preventDefault();
    setOpen((current) => !current);
  });

  return (
    <div className="dock-slot">
      <button
        type="button"
        className="dock-button"
        aria-label="Search tickers"
        aria-keyshortcuts={searchKeys.aria}
        title={`Search tickers (${searchKeys.label})`}
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <SearchIcon />
      </button>
      <Spotlight open={open} label="Search tickers" onClose={close}>
        <HoldingSearch
          onSelect={(item) => {
            close();
            navigate(`${routes.holdings}/${encodeURIComponent(item.symbol)}`, {
              state: { fromSearch: true },
            });
          }}
        />
      </Spotlight>
    </div>
  );
}

/**
 * @typedef {{ username?: string, picture?: string | null, currency?: string }} DockUser
 */

/** @param {{ user: DockUser | null, onLogout: () => void }} props */
function AccountTool({ user, onLogout }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  useDismiss(open, ref, () => setOpen(false));

  return (
    <div className="dock-slot" ref={ref}>
      <button
        type="button"
        className="dock-button"
        aria-label="Account menu"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <span
          className="avatar"
          aria-hidden="true"
          style={user?.picture ? { backgroundImage: `url(${user.picture})` } : undefined}
        />
      </button>
      {open && (
        <div className="dock-popover account-dropdown" role="menu">
          <p className="account-name">
            <span className="muted">Signed in as</span>
            <strong>{user?.username}</strong>
          </p>
          <a
            href={`#${routes.profile}`}
            role="menuitem"
            className="account-item"
            onClick={() => setOpen(false)}
          >
            Profile
          </a>
          <hr className="account-divider" />
          <a
            href={`#${routes.settings}`}
            role="menuitem"
            className="account-item"
            onClick={() => setOpen(false)}
          >
            User Settings
          </a>
          <a
            href={`#${routes.appSettings}`}
            role="menuitem"
            className="account-item"
            onClick={() => setOpen(false)}
          >
            App Settings
          </a>
          <hr className="account-divider" />
          <a
            href={`#${routes.help}`}
            role="menuitem"
            className="account-item"
            aria-keyshortcuts={helpKeys.aria}
            title={`Help (${helpKeys.label})`}
            onClick={() => setOpen(false)}
          >
            Help
          </a>
          <hr className="account-divider" />
          <button type="button" role="menuitem" className="account-item" onClick={onLogout}>
            Log out
          </button>
        </div>
      )}
    </div>
  );
}

/**
 * Floating dock: the app's only chrome. Home, search, screener, balances, currency, theme and profile.
 * @param {{
 *   theme: string,
 *   onThemeChange: (theme: string) => void,
 *   balancesHidden: boolean,
 *   onToggleBalances: () => void,
 *   user: DockUser | null,
 *   onLogout: () => void,
 *   currency?: string,
 * }} props
 */
export function Dock({
  theme,
  onThemeChange,
  balancesHidden,
  onToggleBalances,
  user,
  onLogout,
  currency = defaultCurrency,
}) {
  return (
    <nav className="dock" aria-label="equiCast">
      <NavShortcuts />
      <a
        className="dock-home"
        href={`#${routes.dashboard}`}
        aria-label="Dashboard"
        aria-keyshortcuts={dashboardKeys.aria}
        title={`Dashboard (${dashboardKeys.label})`}
      >
        <LogoMark size={logoSize} />
      </a>
      <span className="dock-divider" aria-hidden="true" />
      <NavArrows />
      <AccountsTool />
      <ImportTool />
      <span className="dock-divider" aria-hidden="true" />
      <WatchlistsTool />
      <GoalsTool />
      <span className="dock-divider" aria-hidden="true" />
      <SearchTool />
      <ScreenerTool />
      <span className="dock-divider" aria-hidden="true" />
      <InfoTool />
      <span className="chip" title="Display currency">
        {currency}
      </span>
      <span className="dock-divider" aria-hidden="true" />
      <button
        type="button"
        className="dock-button"
        aria-label={balancesHidden ? 'Show balances' : 'Hide balances'}
        aria-pressed={balancesHidden}
        onClick={onToggleBalances}
      >
        <EyeIcon crossed={balancesHidden} />
      </button>
      <ThemeMenu theme={theme} onChange={onThemeChange} className="dock-button" opens="up" />
      <span className="dock-divider" aria-hidden="true" />
      <AccountTool user={user} onLogout={onLogout} />
    </nav>
  );
}
