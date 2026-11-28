import { useEffect, useRef, useState } from 'react';
import { LogoMark } from './Logo.jsx';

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
  const ref = useRef(null);
  useDismiss(open, ref, () => setOpen(false));

  return (
    <div className="dock-slot" ref={ref}>
      <button
        type="button"
        className="dock-button"
        aria-label="Search tickers"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <Icon>
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-3.5-3.5" />
        </Icon>
      </button>
      {open && (
        <div className="dock-popover">
          <label className="search">
            <span className="visually-hidden">Ticker</span>
            <input type="search" placeholder="Search tickers…" />
          </label>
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

/** Floating dock: the app's only chrome. Home, search, balances, currency, theme and profile. */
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
