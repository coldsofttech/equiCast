import './Dock.css';
import { useCallback, useEffect, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { HoldingSearch } from '../HoldingSearch/HoldingSearch.jsx';
import { LogoMark } from '../Logo/Logo.jsx';
import { Spotlight } from '../Spotlight/Spotlight.jsx';

function Icon({ children }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width="20"
      height="20"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      aria-hidden="true"
    >
      {children}
    </svg>
  );
}

/** Closes a popover on Escape or a press outside it. */
function useDismiss(open, ref, close) {
  useEffect(() => {
    if (!open) return undefined;
    const dismiss = (event) => {
      const outside = event.type === 'mousedown' && !ref.current?.contains(event.target);
      if (outside || (event.type === 'keydown' && event.key === 'Escape')) close();
    };
    document.addEventListener('mousedown', dismiss);
    document.addEventListener('keydown', dismiss);
    return () => {
      document.removeEventListener('mousedown', dismiss);
      document.removeEventListener('keydown', dismiss);
    };
  }, [open, ref, close]);
}

function SearchTool() {
  const [open, setOpen] = useState(false);
  const close = useCallback(() => setOpen(false), []);
  const navigate = useNavigate();

  useEffect(() => {
    const onKeyDown = (event) => {
      const plain = !event.altKey && !event.shiftKey;
      if ((event.ctrlKey || event.metaKey) && plain && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setOpen((current) => !current);
      }
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, []);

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
        <Icon>
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-3.5-3.5" />
        </Icon>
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

  useEffect(() => {
    const onKeyDown = (event) => {
      const wanted =
        (event.ctrlKey || event.metaKey) &&
        event.shiftKey &&
        !event.altKey &&
        event.key.toLowerCase() === 'k';
      if (!wanted) return;
      event.preventDefault();
      // Already on the Screener: go to its ticker box instead.
      if (pathname === '/screener') document.getElementById('screener-text')?.focus();
      else navigate('/screener');
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [navigate, pathname]);

  return (
    <button
      type="button"
      className="dock-button"
      aria-label="Screener"
      aria-keyshortcuts="Control+Shift+K Meta+Shift+K"
      title="Screener (Ctrl+Shift+K)"
      onClick={() => navigate('/screener')}
    >
      <Icon>
        <path d="M3 5h18l-7 8v6l-4 2v-8L3 5Z" />
      </Icon>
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
      <Icon>
<circle cx="12" cy="12" r="3" />
<path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z" />
      </Icon>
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
        <Icon>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 11v5M12 8h.01" />
        </Icon>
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
        <Icon>
          <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
          <circle cx="12" cy="12" r="3" />
          {balancesHidden && <path d="m3 3 18 18" />}
        </Icon>
      </button>
      <button
        type="button"
        className="dock-button"
        aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
        onClick={onToggleTheme}
      >
        <Icon>
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
        </Icon>
      </button>
      <span className="dock-divider" aria-hidden="true" />
      <AccountTool user={user} onLogout={onLogout} />
    </nav>
  );
}
