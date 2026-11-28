import { Logo } from './Logo.jsx';

function Icon({ children }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width="18"
      height="18"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      aria-hidden="true"
    >
      {children}
    </svg>
  );
}

export function Header({ theme, onToggleTheme, currency = 'GBP' }) {
  return (
    <header className="header">
      <Logo />
      <div className="header-tools">
        <label className="search">
          <Icon>
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" />
          </Icon>
          <span className="visually-hidden">Search tickers</span>
          <input type="search" placeholder="Search tickers…" />
        </label>
        <span className="chip" title="Display currency">
          {currency}
        </span>
        <button type="button" className="icon-button" aria-label="Hide balances">
          <Icon>
            <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
            <circle cx="12" cy="12" r="3" />
          </Icon>
        </button>
        <button
          type="button"
          className="icon-button"
          aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
          onClick={onToggleTheme}
        >
          <Icon>
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
          </Icon>
        </button>
        <button type="button" className="avatar-button" aria-label="Account menu">
          <span className="avatar" aria-hidden="true" />
        </button>
      </div>
    </header>
  );
}
