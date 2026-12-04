import './Dock.css';
import { useCallback, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  EyeIcon,
  FunnelIcon,
  InfoIcon,
  SearchIcon,
  SettingsIcon,
  SunIcon,
} from '../../../icons/glyphs/glyphs.jsx';
import { useDismiss } from '../../../hooks/useDismiss.js';
import { useKeyDown } from '../../../hooks/useKeyDown.js';
import { HoldingSearch } from '../HoldingSearch/HoldingSearch.jsx';
import { LogoMark } from '../Logo/Logo.jsx';
import { Spotlight } from '../Spotlight/Spotlight.jsx';

const isSearchShortcut = (event) =>
  (event.ctrlKey || event.metaKey) &&
  !event.altKey &&
  !event.shiftKey &&
  event.key.toLowerCase() === 'k';

const isScreenerShortcut = (event) =>
  (event.ctrlKey || event.metaKey) &&
  event.shiftKey &&
  !event.altKey &&
  event.key.toLowerCase() === 'k';

function SearchTool() {
  const [open, setOpen] = useState(false);
  const close = useCallback(() => setOpen(false), []);
  const navigate = useNavigate();

  useKeyDown(isSearchShortcut, (event) => {
    event.preventDefault();
    setOpen((current) => !current);
  });

  return (
    <div className="dock-slot">
      <button
        type="button"
        className="dock-button"
        aria-label="Search tickers"
        aria-keyshortcuts="Control+K Meta+K"
        title="Search tickers (Ctrl+K)"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <SearchIcon />
      </button>
      <Spotlight open={open} label="Search tickers" onClose={close}>
        <HoldingSearch
          onSelect={(item) => {
            close();
            navigate(`/holdings/${encodeURIComponent(item.symbol)}`);
          }}
        />
      </Spotlight>
    </div>
  );
}

/** Funnel icon: opens the screener page, or Ctrl+Shift+K (Cmd+Shift+K on macOS) anywhere. */
function ScreenerTool() {
  const navigate = useNavigate();
  const { pathname } = useLocation();

  useKeyDown(isScreenerShortcut, (event) => {
    event.preventDefault();
    // Already on the Screener: go to its ticker box instead.
    if (pathname === '/screener') document.getElementById('screener-text')?.focus();
    else navigate('/screener');
  });

  return (
    <button
      type="button"
      className="dock-button"
      aria-label="Screener"
      aria-keyshortcuts="Control+Shift+K Meta+Shift+K"
      title="Screener (Ctrl+Shift+K)"
      onClick={() => navigate('/screener')}
    >
      <FunnelIcon />
    </button>
  );
}

/** Gear icon: the settings that belong to this computer rather than to an account. */
function AppSettingsTool() {
  const navigate = useNavigate();
  return (
    <button
      type="button"
      className="dock-button"
      aria-label="App settings"
      title="App settings"
      onClick={() => navigate('/app-settings')}
    >
      <SettingsIcon />
    </button>
  );
}

/** Info icon: legal links and data disclaimers, shown on hover, focus or click. */
function InfoTool() {
  const [pinned, setPinned] = useState(false);
  const [hovered, setHovered] = useState(false);
  const ref = useRef(null);
  useDismiss(pinned, ref, () => setPinned(false));
  const open = pinned || hovered;

  return (
    <div
      className="dock-slot"
      ref={ref}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <button
        type="button"
        className="dock-button"
        aria-label="About equiCast data"
        aria-expanded={open}
        onClick={() => setPinned(!pinned)}
      >
        <InfoIcon />
      </button>
      {open && (
        <div className="dock-popover info-popover" role="tooltip">
          <p className="info-links">
            <span>© {new Date().getFullYear()} equiCast</span>
            <a href="#/terms">Terms and Conditions</a>
            <a href="#/privacy">Privacy Policy</a>
            <a href="#/cookies">Cookie Policy</a>
          </p>
          <p className="disclaimer disclaimer-strong">
            Market data refreshes on a periodic ingestion cycle (once a day), not a live real-time
            feed — prices and figures shown may lag the market by up to a day. equiCast is built for
            long-term investment analysis and forecasting, not intraday or high-frequency trading.
          </p>
          <p className="disclaimer">
            Market, dividend and corporate-events data referenced on this page is sourced via Yahoo
            Finance (through the open-source yfinance library), for educational and informational
            purposes only — this is not financial advice, and equiCast is not a registered
            investment adviser or broker-dealer. Risk and valuation metrics such as volatility,
            Sharpe ratio, max drawdown and CAGR are calculated by equiCast itself where Yahoo
            Finance doesn&apos;t provide them directly, and are not sourced from a licensed data
            provider.
          </p>
        </div>
      )}
    </div>
  );
}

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
            href="#/accounts"
            role="menuitem"
            className="account-item"
            onClick={() => setOpen(false)}
          >
            Accounts
          </a>
          <hr className="account-divider" />
          <a
            href="#/profile"
            role="menuitem"
            className="account-item"
            onClick={() => setOpen(false)}
          >
            Profile
          </a>
          <a
            href="#/settings"
            role="menuitem"
            className="account-item"
            onClick={() => setOpen(false)}
          >
            Settings
          </a>
          <button type="button" role="menuitem" className="account-item" onClick={onLogout}>
            Log out
          </button>
        </div>
      )}
    </div>
  );
}

/** Floating dock: the app's only chrome. Home, search, screener, balances, currency, theme and profile. */
export function Dock({
  theme,
  onToggleTheme,
  balancesHidden,
  onToggleBalances,
  user,
  onLogout,
  currency = 'GBP',
}) {
  return (
    <nav className="dock" aria-label="equiCast">
      <a className="dock-home" href="#/dashboard" aria-label="Dashboard">
        <LogoMark size={36} />
      </a>
      <span className="dock-divider" aria-hidden="true" />
      <SearchTool />
      <ScreenerTool />
      <AppSettingsTool />
      <InfoTool />
      <span className="chip" title="Display currency">
        {currency}
      </span>
      <button
        type="button"
        className="dock-button"
        aria-label={balancesHidden ? 'Show balances' : 'Hide balances'}
        aria-pressed={balancesHidden}
        onClick={onToggleBalances}
      >
        <EyeIcon crossed={balancesHidden} />
      </button>
      <button
        type="button"
        className="dock-button"
        aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
        onClick={onToggleTheme}
      >
        <SunIcon />
      </button>
      <span className="dock-divider" aria-hidden="true" />
      <AccountTool user={user} onLogout={onLogout} />
    </nav>
  );
}
